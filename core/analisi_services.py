"""Servizi di dominio e validazione per la tab Analisi (senza dipendenze UI/ORM)."""

from __future__ import annotations

from datetime import date, datetime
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


class AnalisiRepository(Protocol):
    """Contratto di persistenza tra core e storage per la tab Analisi."""

    def list_titolari(self) -> list[str]: ...
    def list_esami(self) -> list[str]: ...
    def list_zone(self) -> list[ZonaDTO]: ...
    def list_analisi(self, titolare: str | None = None) -> list[AnalisiDTO]: ...
    def create_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO: ...
    def update_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO: ...
    def delete_analisi(self, analisi_id: int) -> bool: ...


class AnalisiService:
    """Logica applicativa pura per la gestione di analisi ed esami medici."""

    def __init__(self, repository: AnalisiRepository) -> None:
        self._repo = repository

    def list_titolari(self) -> list[str]:
        return self._repo.list_titolari()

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
            rows = [r for r in rows if not r.esito.strip()]
        return sorted(
            rows,
            key=lambda a: (
                bool(a.esito.strip()),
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
