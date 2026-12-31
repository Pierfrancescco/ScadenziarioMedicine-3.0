"""Importer isolato e idempotente dei CSV legacy (elenco-farmaci.csv e scadenziario.csv)."""

from __future__ import annotations

import csv
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from core.analisi_services import parse_datetime_flexible
from core.services import parse_bool_flexible, parse_date_flexible
from storage.database import db
from storage.models import Analisi, Esame, Farmaco, Ricetta, Specialita, Tipologia, Titolare, Visita, Zona

ANALISI_HEADER = [
    "titolare",
    "prescrizione",
    "esame",
    "zona",
    "specifico",
    "struttura",
    "data_prescrizione",
    "data_appuntamento",
    "esito",
]
VISITE_HEADER = [
    "titolare",
    "specialita",
    "medico",
    "struttura",
    "motivo",
    "data_prescrizione",
    "data_appuntamento",
    "prescrizione",
    "referto",
    "annullata",
]

ELENCO_FARMACI_HEADER = ["nome", "mg", "tipologia", "quantita"]
SCADENZIARIO_HEADER = [
    "titolare",
    "farmaco",
    "mg",
    "tipologia",
    "quantita",
    "confezioni_prescritte",
    "ultima_ricetta",
    "prossima_ricetta",
    "ritirato",
    "ricetta",
]


@dataclass
class ImportStats:
    """Statistiche di esecuzione di un import CSV."""

    processed: int = 0
    inserted: int = 0
    skipped: int = 0
    errors: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.errors is None:
            self.errors = []


def detect_delimiter(sample_line: str) -> str:
    """Rileva il separatore prevalente (';' o ',') su una riga CSV."""
    return ";" if sample_line.count(";") > sample_line.count(",") else ","


def _read_csv_lines(csv_path: Path) -> tuple[str, list[list[str]]]:
    raw_text = csv_path.read_text(encoding="utf-8-sig", errors="replace")
    lines = [ln for ln in raw_text.splitlines() if ln.strip()]
    if not lines:
        return ",", []
    delim = detect_delimiter(lines[0])
    rows = list(csv.reader(lines, delimiter=delim))
    return delim, rows


def ensure_scadenziario_header(csv_path: Path, backup_dir: Path | None = None) -> bool:
    """Aggiunge l'intestazione a scadenziario.csv se mancante, creando prima un backup.

    Ritorna True se l'intestazione è stata aggiunta, False se era già presente o file vuoto.
    """
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    raw_bytes = csv_path.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    non_empty = [ln for ln in lines if ln.strip()]
    if not non_empty:
        return False

    delim = detect_delimiter(non_empty[0])
    first_cells = [c.strip().lower() for c in next(csv.reader([non_empty[0]], delimiter=delim))]
    if first_cells[:2] == ["titolare", "farmaco"]:
        return False

    if backup_dir is not None:
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.copy2(csv_path, backup_dir / f"{csv_path.stem}_{stamp}.csv.bak")
    else:
        shutil.copy2(csv_path, csv_path.with_suffix(".csv.bak"))

    header_line = delim.join(SCADENZIARIO_HEADER)
    newline = "\r\n" if "\r\n" in text else "\n"
    updated_text = header_line + newline + text.lstrip("\r\n")
    if not updated_text.endswith(newline):
        updated_text += newline

    encoding = "utf-8-sig" if has_bom else "utf-8"
    csv_path.write_text(updated_text, encoding=encoding)
    return True


def _normalize_header(row: list[str]) -> list[str]:
    return [cell.strip().lower() for cell in row]


def import_tipologie(csv_path: Path) -> ImportStats:
    """Importa Tipologie.csv (colonna tipologia) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["tipologia"] else 0

    with db.atomic():
        for row in rows[start_idx:]:
            stats.processed += 1
            nome = row[0].strip() if row else ""
            if not nome:
                stats.skipped += 1
                continue
            _, created = Tipologia.get_or_create(nome=nome)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_esami(csv_path: Path) -> ImportStats:
    """Importa Esami.csv (colonna Categoria) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["categoria"] else 0

    with db.atomic():
        for row in rows[start_idx:]:
            stats.processed += 1
            categoria = row[0].strip() if row else ""
            if not categoria:
                stats.skipped += 1
                continue
            _, created = Esame.get_or_create(categoria=categoria)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_zone(csv_path: Path) -> ImportStats:
    """Importa Zone.csv (Macro-Area;Distretto Specifico) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["macro-area"] else 0

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            padded = [c.strip() for c in row] + [""] * max(0, 2 - len(row))
            macro, distretto = padded[:2]
            if not macro or macro.lower() == "macro-area":
                stats.skipped += 1
                continue
            _, created = Zona.get_or_create(macro_area=macro, distretto_specifico=distretto)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_analisi(csv_path: Path) -> ImportStats:
    """Importa Analisi.csv nella tabella analisi in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    has_header = header[:2] == ["titolare", "prescrizione"]
    start_idx = 1 if has_header else 0
    has_struttura = has_header and "struttura" in header

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            if has_struttura:
                padded = [c.strip() for c in row] + [""] * max(0, 9 - len(row))
                (
                    titolare_nome,
                    prescrizione_pdf,
                    esame_nome,
                    zona_macro,
                    specifico,
                    struttura,
                    data_prescr_raw,
                    data_app_raw,
                    esito_pdf,
                ) = padded[:9]
            else:
                padded = [c.strip() for c in row] + [""] * max(0, 8 - len(row))
                (
                    titolare_nome,
                    prescrizione_pdf,
                    esame_nome,
                    zona_macro,
                    specifico,
                    data_prescr_raw,
                    data_app_raw,
                    esito_pdf,
                ) = padded[:8]
                struttura = ""

            if not titolare_nome or not esame_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o esame mancante")
                continue

            try:
                data_prescr = parse_date_flexible(data_prescr_raw)
                data_app = parse_datetime_flexible(data_app_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            esame_obj, _ = Esame.get_or_create(categoria=esame_nome)
            zona_obj = None
            if zona_macro:
                zona_obj, _ = Zona.get_or_create(
                    macro_area=zona_macro,
                    distretto_specifico=specifico,
                )

            _, created = Analisi.get_or_create(
                titolare=titolare_obj,
                prescrizione=prescrizione_pdf,
                esame=esame_obj,
                zona=zona_obj,
                specifico=specifico,
                struttura=struttura,
                data_prescrizione=data_prescr,
                data_appuntamento=data_app,
                esito=esito_pdf,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_visite(csv_path: Path) -> ImportStats:
    """Importa visite.csv nella tabella visite in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    has_header = header[:2] == ["titolare", "specialita"]
    start_idx = 1 if has_header else 0
    is_legacy_9col = has_header and "medico_struttura" in header

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            if is_legacy_9col:
                padded = [c.strip() for c in row] + [""] * max(0, 9 - len(row))
                (
                    titolare_nome,
                    specialita_nome,
                    medico_struttura,
                    motivo,
                    data_prescr_raw,
                    data_app_raw,
                    prescrizione_pdf,
                    referto_pdf,
                    annullata_raw,
                ) = padded[:9]
                if " - " in medico_struttura:
                    medico, struttura = [p.strip() for p in medico_struttura.split(" - ", 1)]
                else:
                    medico, struttura = medico_struttura, ""
            else:
                padded = [c.strip() for c in row] + [""] * max(0, 10 - len(row))
                (
                    titolare_nome,
                    specialita_nome,
                    medico,
                    struttura,
                    motivo,
                    data_prescr_raw,
                    data_app_raw,
                    prescrizione_pdf,
                    referto_pdf,
                    annullata_raw,
                ) = padded[:10]

            if not titolare_nome or not specialita_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o specialità mancante")
                continue

            try:
                data_prescr = parse_date_flexible(data_prescr_raw)
                data_app = parse_datetime_flexible(data_app_raw)
                annullata = parse_bool_flexible(annullata_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            spec_obj, _ = Specialita.get_or_create(nome=specialita_nome)

            _, created = Visita.get_or_create(
                titolare=titolare_obj,
                specialita=spec_obj,
                medico=medico,
                struttura=struttura,
                motivo=motivo,
                data_prescrizione=data_prescr,
                data_appuntamento=data_app,
                prescrizione=prescrizione_pdf,
                referto=referto_pdf,
                annullata=annullata,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_elenco_farmaci(csv_path: Path) -> ImportStats:
    """Importa elenco-farmaci.csv (nome,mg,tipologia,quantita) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["nome"] else 0

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            padded = [c.strip() for c in row] + [""] * max(0, 4 - len(row))
            nome, mg, tipologia_nome, quantita = padded[:4]
            if not nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: nome farmaco mancante")
                continue

            tipologia_obj = None
            if tipologia_nome:
                tipologia_obj, _ = Tipologia.get_or_create(nome=tipologia_nome)

            _, created = Farmaco.get_or_create(
                nome=nome,
                mg=mg,
                tipologia=tipologia_obj,
                quantita=quantita,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_esami(csv_path: Path) -> ImportStats:
    """Importa Esami.csv (colonna Categoria) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["categoria"] else 0

    with db.atomic():
        for row in rows[start_idx:]:
            stats.processed += 1
            categoria = row[0].strip() if row else ""
            if not categoria:
                stats.skipped += 1
                continue
            _, created = Esame.get_or_create(categoria=categoria)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_zone(csv_path: Path) -> ImportStats:
    """Importa Zone.csv (Macro-Area;Distretto Specifico) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["macro-area"] else 0

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            padded = [c.strip() for c in row] + [""] * max(0, 2 - len(row))
            macro, distretto = padded[:2]
            if not macro or macro.lower() == "macro-area":
                stats.skipped += 1
                continue
            _, created = Zona.get_or_create(macro_area=macro, distretto_specifico=distretto)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_analisi(csv_path: Path) -> ImportStats:
    """Importa Analisi.csv nella tabella analisi in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    has_header = header[:2] == ["titolare", "prescrizione"]
    start_idx = 1 if has_header else 0
    has_struttura = has_header and "struttura" in header

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            if has_struttura:
                padded = [c.strip() for c in row] + [""] * max(0, 9 - len(row))
                (
                    titolare_nome,
                    prescrizione_pdf,
                    esame_nome,
                    zona_macro,
                    specifico,
                    struttura,
                    data_prescr_raw,
                    data_app_raw,
                    esito_pdf,
                ) = padded[:9]
            else:
                padded = [c.strip() for c in row] + [""] * max(0, 8 - len(row))
                (
                    titolare_nome,
                    prescrizione_pdf,
                    esame_nome,
                    zona_macro,
                    specifico,
                    data_prescr_raw,
                    data_app_raw,
                    esito_pdf,
                ) = padded[:8]
                struttura = ""

            if not titolare_nome or not esame_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o esame mancante")
                continue

            try:
                data_prescr = parse_date_flexible(data_prescr_raw)
                data_app = parse_datetime_flexible(data_app_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            esame_obj, _ = Esame.get_or_create(categoria=esame_nome)
            zona_obj = None
            if zona_macro:
                zona_obj, _ = Zona.get_or_create(
                    macro_area=zona_macro,
                    distretto_specifico=specifico,
                )

            _, created = Analisi.get_or_create(
                titolare=titolare_obj,
                prescrizione=prescrizione_pdf,
                esame=esame_obj,
                zona=zona_obj,
                specifico=specifico,
                struttura=struttura,
                data_prescrizione=data_prescr,
                data_appuntamento=data_app,
                esito=esito_pdf,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_visite(csv_path: Path) -> ImportStats:
    """Importa visite.csv nella tabella visite in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    has_header = header[:2] == ["titolare", "specialita"]
    start_idx = 1 if has_header else 0
    is_legacy_9col = has_header and "medico_struttura" in header

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            if is_legacy_9col:
                padded = [c.strip() for c in row] + [""] * max(0, 9 - len(row))
                (
                    titolare_nome,
                    specialita_nome,
                    medico_struttura,
                    motivo,
                    data_prescr_raw,
                    data_app_raw,
                    prescrizione_pdf,
                    referto_pdf,
                    annullata_raw,
                ) = padded[:9]
                if " - " in medico_struttura:
                    medico, struttura = [p.strip() for p in medico_struttura.split(" - ", 1)]
                else:
                    medico, struttura = medico_struttura, ""
            else:
                padded = [c.strip() for c in row] + [""] * max(0, 10 - len(row))
                (
                    titolare_nome,
                    specialita_nome,
                    medico,
                    struttura,
                    motivo,
                    data_prescr_raw,
                    data_app_raw,
                    prescrizione_pdf,
                    referto_pdf,
                    annullata_raw,
                ) = padded[:10]

            if not titolare_nome or not specialita_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o specialità mancante")
                continue

            try:
                data_prescr = parse_date_flexible(data_prescr_raw)
                data_app = parse_datetime_flexible(data_app_raw)
                annullata = parse_bool_flexible(annullata_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            spec_obj, _ = Specialita.get_or_create(nome=specialita_nome)

            _, created = Visita.get_or_create(
                titolare=titolare_obj,
                specialita=spec_obj,
                medico=medico,
                struttura=struttura,
                motivo=motivo,
                data_prescrizione=data_prescr,
                data_appuntamento=data_app,
                prescrizione=prescrizione_pdf,
                referto=referto_pdf,
                annullata=annullata,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def _parse_int(raw_value: str, default: int = 1) -> int:
    text = raw_value.strip()
    if not text:
        return default
    return int(text)


def import_scadenziario(csv_path: Path) -> ImportStats:
    """Importa scadenziario.csv (con o senza header) nella tabella ricette in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:2] == ["titolare", "farmaco"] else 0

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            padded = [c.strip() for c in row] + [""] * max(0, 10 - len(row))
            (
                titolare_nome,
                farmaco_nome,
                mg,
                tipologia_nome,
                quantita,
                conf_raw,
                ultima_raw,
                prossima_raw,
                ritirato_raw,
                ricetta_pdf,
            ) = padded[:10]

            if not titolare_nome or not farmaco_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o farmaco mancante")
                continue

            try:
                confezioni = _parse_int(conf_raw, default=1)
                ultima_dt = parse_date_flexible(ultima_raw)
                prossima_dt = parse_date_flexible(prossima_raw)
                ritirato = parse_bool_flexible(ritirato_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            tipologia_obj = None
            if tipologia_nome:
                tipologia_obj, _ = Tipologia.get_or_create(nome=tipologia_nome)

            farmaco_obj, _ = Farmaco.get_or_create(
                nome=farmaco_nome,
                mg=mg,
                tipologia=tipologia_obj,
                quantita=quantita,
            )

            _, created = Ricetta.get_or_create(
                titolare=titolare_obj,
                farmaco=farmaco_obj,
                confezioni_prescritte=confezioni,
                ultima_ricetta=ultima_dt,
                prossima_ricetta=prossima_dt,
                ritirato=ritirato,
                ricetta=ricetta_pdf,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_esami(csv_path: Path) -> ImportStats:
    """Importa Esami.csv (colonna Categoria) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["categoria"] else 0

    with db.atomic():
        for row in rows[start_idx:]:
            stats.processed += 1
            categoria = row[0].strip() if row else ""
            if not categoria:
                stats.skipped += 1
                continue
            _, created = Esame.get_or_create(categoria=categoria)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_zone(csv_path: Path) -> ImportStats:
    """Importa Zone.csv (Macro-Area;Distretto Specifico) in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    start_idx = 1 if header[:1] == ["macro-area"] else 0

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            padded = [c.strip() for c in row] + [""] * max(0, 2 - len(row))
            macro, distretto = padded[:2]
            if not macro or macro.lower() == "macro-area":
                stats.skipped += 1
                continue
            _, created = Zona.get_or_create(macro_area=macro, distretto_specifico=distretto)
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_analisi(csv_path: Path) -> ImportStats:
    """Importa Analisi.csv nella tabella analisi in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    has_header = header[:2] == ["titolare", "prescrizione"]
    start_idx = 1 if has_header else 0
    has_struttura = has_header and "struttura" in header

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            if has_struttura:
                padded = [c.strip() for c in row] + [""] * max(0, 9 - len(row))
                (
                    titolare_nome,
                    prescrizione_pdf,
                    esame_nome,
                    zona_macro,
                    specifico,
                    struttura,
                    data_prescr_raw,
                    data_app_raw,
                    esito_pdf,
                ) = padded[:9]
            else:
                padded = [c.strip() for c in row] + [""] * max(0, 8 - len(row))
                (
                    titolare_nome,
                    prescrizione_pdf,
                    esame_nome,
                    zona_macro,
                    specifico,
                    data_prescr_raw,
                    data_app_raw,
                    esito_pdf,
                ) = padded[:8]
                struttura = ""

            if not titolare_nome or not esame_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o esame mancante")
                continue

            try:
                data_prescr = parse_date_flexible(data_prescr_raw)
                data_app = parse_datetime_flexible(data_app_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            esame_obj, _ = Esame.get_or_create(categoria=esame_nome)
            zona_obj = None
            if zona_macro:
                zona_obj, _ = Zona.get_or_create(
                    macro_area=zona_macro,
                    distretto_specifico=specifico,
                )

            _, created = Analisi.get_or_create(
                titolare=titolare_obj,
                prescrizione=prescrizione_pdf,
                esame=esame_obj,
                zona=zona_obj,
                specifico=specifico,
                struttura=struttura,
                data_prescrizione=data_prescr,
                data_appuntamento=data_app,
                esito=esito_pdf,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats


def import_visite(csv_path: Path) -> ImportStats:
    """Importa visite.csv nella tabella visite in modo idempotente."""
    stats = ImportStats()
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    _, rows = _read_csv_lines(csv_path)
    if not rows:
        return stats

    header = _normalize_header(rows[0])
    has_header = header[:2] == ["titolare", "specialita"]
    start_idx = 1 if has_header else 0
    is_legacy_9col = has_header and "medico_struttura" in header

    with db.atomic():
        for line_no, row in enumerate(rows[start_idx:], start=start_idx + 1):
            stats.processed += 1
            if is_legacy_9col:
                padded = [c.strip() for c in row] + [""] * max(0, 9 - len(row))
                (
                    titolare_nome,
                    specialita_nome,
                    medico_struttura,
                    motivo,
                    data_prescr_raw,
                    data_app_raw,
                    prescrizione_pdf,
                    referto_pdf,
                    annullata_raw,
                ) = padded[:9]
                if " - " in medico_struttura:
                    medico, struttura = [p.strip() for p in medico_struttura.split(" - ", 1)]
                else:
                    medico, struttura = medico_struttura, ""
            else:
                padded = [c.strip() for c in row] + [""] * max(0, 10 - len(row))
                (
                    titolare_nome,
                    specialita_nome,
                    medico,
                    struttura,
                    motivo,
                    data_prescr_raw,
                    data_app_raw,
                    prescrizione_pdf,
                    referto_pdf,
                    annullata_raw,
                ) = padded[:10]

            if not titolare_nome or not specialita_nome:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: titolare o specialità mancante")
                continue

            try:
                data_prescr = parse_date_flexible(data_prescr_raw)
                data_app = parse_datetime_flexible(data_app_raw)
                annullata = parse_bool_flexible(annullata_raw)
            except ValueError as exc:
                stats.skipped += 1
                stats.errors.append(f"Riga {line_no}: {exc}")
                continue

            titolare_obj, _ = Titolare.get_or_create(nome=titolare_nome)
            spec_obj, _ = Specialita.get_or_create(nome=specialita_nome)

            _, created = Visita.get_or_create(
                titolare=titolare_obj,
                specialita=spec_obj,
                medico=medico,
                struttura=struttura,
                motivo=motivo,
                data_prescrizione=data_prescr,
                data_appuntamento=data_app,
                prescrizione=prescrizione_pdf,
                referto=referto_pdf,
                annullata=annullata,
            )
            if created:
                stats.inserted += 1
            else:
                stats.skipped += 1
    return stats
