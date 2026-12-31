"""Esportazione e sincronizzazione atomica DB -> CSV (UTF-8-SIG compatibile con Excel)."""

from __future__ import annotations

import csv
import logging
import os
from datetime import date, datetime
from pathlib import Path

from core.models import AnalisiDTO, FarmacoDTO, RicettaDTO, VisitaDTO

logger = logging.getLogger(__name__)


def _fmt_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value is not None else ""


def _fmt_datetime(value: datetime | None) -> str:
    if value is None:
        return ""
    if value.hour == 0 and value.minute == 0:
        return value.strftime("%d/%m/%Y")
    return value.strftime("%d/%m/%Y %H:%M")


def _write_csv_atomic(csv_path: Path, header: list[str], rows: list[list[str]]) -> bool:
    """Scrive un CSV in UTF-8 con BOM in modo atomico; ritorna False se il file è bloccato (es. aperto in Excel)."""
    try:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = csv_path.with_name(f"{csv_path.name}.tmp")
        with tmp_path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.writer(handle, delimiter=",")
            writer.writerow(header)
            writer.writerows(rows)
        os.replace(tmp_path, csv_path)
        return True
    except OSError as exc:
        logger.warning("Impossibile aggiornare il file CSV %s (forse aperto in Excel): %s", csv_path, exc)
        return False


def export_ricette_csv(ricette: list[RicettaDTO], csv_path: Path) -> bool:
    """Esporta tutte le ricette in csv/scadenziario.csv."""
    header = [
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
    data = [
        [
            r.titolare,
            r.farmaco,
            r.mg,
            r.tipologia,
            r.quantita,
            str(r.confezioni_prescritte),
            _fmt_date(r.ultima_ricetta),
            _fmt_date(r.prossima_ricetta),
            "Sì" if r.ritirato else "No",
            r.ricetta,
        ]
        for r in ricette
    ]
    return _write_csv_atomic(csv_path, header, data)


def export_farmaci_csv(farmaci: list[FarmacoDTO], csv_path: Path) -> bool:
    """Esporta l'anagrafica farmaci in csv/elenco-farmaci.csv."""
    header = ["nome", "mg", "tipologia", "quantita"]
    data = [[f.nome, f.mg, f.tipologia, f.quantita] for f in farmaci]
    return _write_csv_atomic(csv_path, header, data)


def export_analisi_csv(analisi: list[AnalisiDTO], csv_path: Path) -> bool:
    """Esporta tutte le analisi in csv/Analisi.csv (9 colonne, inclusa struttura)."""
    header = [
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
    data = [
        [
            a.titolare,
            a.prescrizione,
            a.esame,
            a.zona,
            a.specifico,
            a.struttura,
            _fmt_date(a.data_prescrizione),
            _fmt_datetime(a.data_appuntamento),
            a.esito if a.esito else ("ANNULLATA" if a.annullata else ""),
        ]
        for a in analisi
    ]
    return _write_csv_atomic(csv_path, header, data)


def export_visite_csv(visite: list[VisitaDTO], csv_path: Path) -> bool:
    """Esporta tutte le visite specialistiche in csv/visite.csv (10 colonne)."""
    header = [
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
    data = [
        [
            v.titolare,
            v.specialita,
            v.medico,
            v.struttura,
            v.motivo,
            _fmt_date(v.data_prescrizione),
            _fmt_datetime(v.data_appuntamento),
            v.prescrizione,
            v.referto,
            "Sì" if v.annullata else "No",
        ]
        for v in visite
    ]
    return _write_csv_atomic(csv_path, header, data)
