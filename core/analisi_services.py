"""Servizi di dominio e validazione per la tab Analisi (senza dipendenze UI/ORM)."""

from __future__ import annotations

from datetime import date, datetime
from difflib import SequenceMatcher
import re
import unicodedata
from typing import Protocol

from core.models import AnalisiDTO, ZonaDTO
from core.services import parse_date_flexible

_DATETIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %H.%M",
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y %H.%M",
)


def parse_datetime_flexible(raw_value: str | datetime | date | None) -> datetime | None:
    """Converte stringhe data/ora (ISO o italiane) in ``datetime``, oppure None se vuote."""
    if raw_value is None:
        return None
    if isinstance(raw_value, datetime):
        return raw_value
    if isinstance(raw_value, date):
        return datetime(raw_value.year, raw_value.month, raw_value.day)
    text = raw_value.strip()
    if not text:
        return None
    for fmt in _DATETIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    parsed_date = parse_date_flexible(text)
    if parsed_date is not None:
        return datetime(parsed_date.year, parsed_date.month, parsed_date.day)
    return None


_STOPWORDS = {"di", "del", "della", "delle", "dei", "degli", "da", "e", "ed", "in", "per", "con", "su", "a", "al", "alla", "il", "lo", "la", "i", "gli", "le", "esame", "esami", "visita", "visite"}


def _normalize_label(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    tokens = [t for t in re.findall(r"[a-z0-9]+", ascii_only) if t not in _STOPWORDS]
    return " ".join(tokens) if tokens else ascii_only


def find_similar_entry(
    candidate: str,
    existing: list[str],
    threshold: float = 0.80,
) -> str | None:
    """Trova una voce esistente semanticamente/lessicalmente equivalente a ``candidate``."""
    norm_cand = _normalize_label(candidate)
    if not norm_cand:
        return None

    cand_tokens = set(norm_cand.split())
    best_match: str | None = None
    best_score = 0.0

    for item in existing:
        norm_item = _normalize_label(item)
        if not norm_item:
            continue
        if norm_cand == norm_item:
            return item

        item_tokens = set(norm_item.split())
        if len(norm_cand) >= 4 and len(norm_item) >= 4:
            if norm_cand in norm_item or norm_item in norm_cand:
                score = 0.90
            elif cand_tokens and item_tokens and (cand_tokens <= item_tokens or item_tokens <= cand_tokens):
                score = 0.85
            else:
                score = SequenceMatcher(None, norm_cand, norm_item).ratio()
        else:
            score = SequenceMatcher(None, norm_cand, norm_item).ratio()

        if score >= threshold and score > best_score:
            best_score = score
            best_match = item

    return best_match


class AnalisiRepository(Protocol):
    """Contratto di persistenza tra core e storage per la tab Analisi."""

    def list_titolari(self) -> list[str]: ...
    def get_titolare_pdf_dir(self, titolare: str) -> str: ...
    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str: ...
    def list_esami(self) -> list[str]: ...
    def list_zone(self) -> list[ZonaDTO]: ...
    def add_esame(self, categoria: str) -> str: ...
    def rename_esame(self, old_categoria: str, new_categoria: str) -> str: ...
    def add_zona(self, macro_area: str, distretto_specifico: str = "") -> ZonaDTO: ...
    def rename_macro_area(self, old_macro: str, new_macro: str) -> str: ...
    def rename_distretto(self, macro_area: str, old_distretto: str, new_distretto: str) -> str: ...
    def list_analisi(self, titolare: str | None = None) -> list[AnalisiDTO]: ...
    def create_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO: ...
    def update_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO: ...
    def delete_analisi(self, analisi_id: int) -> bool: ...
    def mark_analisi_notified(self, analisi_id: int, tags: set[str]) -> bool: ...


class AnalisiService:
    """Logica applicativa pura per la gestione di analisi ed esami medici."""

    def __init__(self, repository: AnalisiRepository) -> None:
        self._repo = repository

    @property
    def repository(self) -> AnalisiRepository:
        return self._repo

    def list_titolari(self) -> list[str]:
        return self._repo.list_titolari()

    def get_titolare_pdf_dir(self, titolare: str) -> str:
        return self._repo.get_titolare_pdf_dir(titolare)

    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str:
        clean_name = titolare.strip()
        if not clean_name:
            raise ValueError("Seleziona o inserisci prima il nome del titolare.")
        return self._repo.set_titolare_pdf_dir(clean_name, folder.strip())

    def list_esami(self) -> list[str]:
        return self._repo.list_esami()

    def list_zone(self) -> list[ZonaDTO]:
        return self._repo.list_zone()

    def list_macro_aree(self) -> list[str]:
        seen: dict[str, None] = {}
        for z in self._repo.list_zone():
            if z.macro_area not in seen:
                seen[z.macro_area] = None
        return list(seen.keys())

    def list_distretti(self, macro_area: str) -> list[str]:
        target = macro_area.strip().lower()
        return [
            z.distretto_specifico
            for z in self._repo.list_zone()
            if z.macro_area.strip().lower() == target
        ]

    def list_analisi(
        self,
        titolare: str | None = None,
        only_pending: bool = False,
    ) -> list[AnalisiDTO]:
        filtro = titolare.strip() if titolare and titolare.strip() else None
        rows = self._repo.list_analisi(titolare=filtro)
        if only_pending:
            rows = [r for r in rows if not r.esito.strip() and not r.annullata]
        return sorted(
            rows,
            key=lambda a: (
                bool(a.esito.strip()) or a.annullata,
                a.data_appuntamento is None,
                a.data_appuntamento or datetime.max,
                a.data_prescrizione is None,
                -(a.data_prescrizione.toordinal() if a.data_prescrizione else 0),
                a.titolare.lower(),
            ),
        )

    def create_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO:
        if not analisi.titolare.strip():
            raise ValueError("Il titolare è obbligatorio.")
        if not analisi.esame.strip():
            raise ValueError("La tipologia di esame è obbligatoria.")
        return self._repo.create_analisi(analisi)

    def update_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO:
        if analisi.id is None:
            raise ValueError("ID analisi mancante per la modifica.")
        if not analisi.titolare.strip():
            raise ValueError("Il titolare è obbligatorio.")
        if not analisi.esame.strip():
            raise ValueError("La tipologia di esame è obbligatoria.")
        return self._repo.update_analisi(analisi)

    def delete_analisi(self, analisi_id: int) -> bool:
        return self._repo.delete_analisi(analisi_id)

    def add_or_replace_esame(self, new_categoria: str) -> tuple[str, str | None]:
        clean = new_categoria.strip()
        if not clean:
            raise ValueError("Il nome dell'esame è obbligatorio.")
        existing = self._repo.list_esami()
        match = find_similar_entry(clean, existing)
        if match is not None and match != clean:
            saved = self._repo.rename_esame(match, clean)
            return saved, match
        saved = self._repo.add_esame(clean)
        return saved, None

    def add_or_replace_macro_area(self, new_macro: str) -> tuple[str, str | None]:
        clean = new_macro.strip()
        if not clean:
            raise ValueError("Il nome della zona/apparato è obbligatorio.")
        existing = self.list_macro_aree()
        match = find_similar_entry(clean, existing)
        if match is not None and match != clean:
            saved = self._repo.rename_macro_area(match, clean)
            return saved, match
        self._repo.add_zona(clean, "")
        return clean, None

    def add_or_replace_distretto(self, macro_area: str, new_distretto: str) -> tuple[str, str | None]:
        clean_macro = macro_area.strip()
        clean_dist = new_distretto.strip()
        if not clean_macro:
            raise ValueError("Seleziona prima una Zona / Apparato.")
        if not clean_dist:
            raise ValueError("Il nome del distretto specifico è obbligatorio.")
        existing = self.list_distretti(clean_macro)
        match = find_similar_entry(clean_dist, existing)
        if match is not None and match != clean_dist:
            saved = self._repo.rename_distretto(clean_macro, match, clean_dist)
            return saved, match
        self._repo.add_zona(clean_macro, clean_dist)
        return clean_dist, None
