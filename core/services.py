"""Servizi di dominio e validazione per la tab Farmaci (senza dipendenze UI/ORM)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Protocol

from core.models import FarmacoDTO, RicettaDTO

_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y")


def parse_date_flexible(raw_value: str | date | None) -> date | None:
    """Converte stringhe data comuni (ISO o italiane) in ``date``, oppure None se vuote."""
    if raw_value is None:
        return None
    if isinstance(raw_value, datetime):
        return raw_value.date()
    if isinstance(raw_value, date):
        return raw_value
    text = raw_value.strip()
    if not text:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Formato data non valido: {raw_value!r}")


def parse_bool_flexible(raw_value: str | bool | int | None) -> bool:
    """Converte rappresentazioni testuali/numeriche comuni in booleano."""
    if isinstance(raw_value, bool):
        return raw_value
    if isinstance(raw_value, int):
        return raw_value != 0
    if raw_value is None:
        return False
    normalized = raw_value.strip().lower()
    if normalized in {"1", "true", "si", "sì", "s", "yes", "y", "ritirato"}:
        return True
    if normalized in {"", "0", "false", "no", "n", "da ritirare"}:
        return False
    raise ValueError(f"Valore booleano non valido: {raw_value!r}")


class FarmaciRepository(Protocol):
    """Contratto di persistenza tra core e storage per la tab Farmaci."""

    def list_titolari(self) -> list[str]: ...
    def get_titolare_pdf_dir(self, titolare: str) -> str: ...
    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str: ...
    def list_tipologie(self) -> list[str]: ...
    def list_farmaci(self) -> list[FarmacoDTO]: ...
    def upsert_farmaco(self, farmaco: FarmacoDTO) -> FarmacoDTO: ...
    def update_farmaco(self, farmaco: FarmacoDTO) -> FarmacoDTO: ...
    def delete_farmaco(self, farmaco_id: int) -> bool: ...
    def list_ricette(self, titolare: str | None = None) -> list[RicettaDTO]: ...
    def create_ricetta(self, ricetta: RicettaDTO) -> RicettaDTO: ...
    def update_ricetta(self, ricetta: RicettaDTO) -> RicettaDTO: ...
    def set_ritirato(self, ricetta_id: int, ritirato: bool) -> bool: ...
    def delete_ricetta(self, ricetta_id: int) -> bool: ...
    def get_notification_days(self, default: int = 7) -> int: ...
    def set_notification_days(self, days: int) -> None: ...
    def get_notification_recipient(self, default: str = "") -> str: ...
    def set_notification_recipient(self, recipient: str) -> None: ...


class FarmaciService:
    """Logica applicativa pura per la gestione di farmaci e ricette."""

    def __init__(self, repository: FarmaciRepository) -> None:
        self._repo = repository

    @property
    def repository(self) -> FarmaciRepository:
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

    def list_tipologie(self) -> list[str]:
        return self._repo.list_tipologie()

    def list_farmaci(self) -> list[FarmacoDTO]:
        return self._repo.list_farmaci()

    def save_farmaco(self, nome: str, mg: str, tipologia: str, quantita: str) -> FarmacoDTO:
        clean_nome = nome.strip()
        if not clean_nome:
            raise ValueError("Il nome del farmaco è obbligatorio.")
        dto = FarmacoDTO(
            nome=clean_nome,
            mg=mg.strip(),
            tipologia=tipologia.strip(),
            quantita=quantita.strip(),
        )
        return self._repo.upsert_farmaco(dto)

    def update_farmaco(self, farmaco: FarmacoDTO) -> FarmacoDTO:
        if farmaco.id is None:
            raise ValueError("ID farmaco mancante per la modifica.")
        clean_nome = farmaco.nome.strip()
        if not clean_nome:
            raise ValueError("Il nome del farmaco è obbligatorio.")
        dto = FarmacoDTO(
            id=farmaco.id,
            nome=clean_nome,
            mg=farmaco.mg.strip(),
            tipologia=farmaco.tipologia.strip(),
            quantita=farmaco.quantita.strip(),
        )
        return self._repo.update_farmaco(dto)

    def delete_farmaco(self, farmaco_id: int) -> bool:
        return self._repo.delete_farmaco(farmaco_id)

    def list_ricette(
        self,
        titolare: str | None = None,
        ignored_names: set[str] | None = None,
        latest_only: bool = False,
    ) -> list[RicettaDTO]:
        filtro = titolare.strip() if titolare and titolare.strip() else None
        rows = self._repo.list_ricette(titolare=filtro)

        if ignored_names:
            normalized_ignored = {n.strip().upper() for n in ignored_names if n.strip()}
            rows = [r for r in rows if r.farmaco.strip().upper() not in normalized_ignored]

        if latest_only:
            latest_map: dict[tuple[str, str], RicettaDTO] = {}
            for r in rows:
                key = (r.titolare.strip().lower(), r.farmaco.strip().lower())
                prev = latest_map.get(key)
                if prev is None or self._recency_key(r) > self._recency_key(prev):
                    latest_map[key] = r
            rows = list(latest_map.values())

        return sorted(
            rows,
            key=lambda r: (
                r.ritirato,
                r.prossima_ricetta is None,
                r.prossima_ricetta or date.max,
                r.titolare.lower(),
                r.farmaco.lower(),
            ),
        )

    @staticmethod
    def _recency_key(ricetta: RicettaDTO) -> tuple[date, date, int]:
        return (
            ricetta.ultima_ricetta or date.min,
            ricetta.prossima_ricetta or date.min,
            ricetta.id or 0,
        )

    def create_ricetta(self, ricetta: RicettaDTO) -> RicettaDTO:
        if not ricetta.titolare.strip():
            raise ValueError("Il titolare è obbligatorio.")
        if not ricetta.farmaco.strip():
            raise ValueError("Il nome del farmaco è obbligatorio.")
        if ricetta.confezioni_prescritte < 0:
            raise ValueError("Le confezioni prescritte non possono essere negative.")
        return self._repo.create_ricetta(ricetta)

    def update_ricetta(self, ricetta: RicettaDTO) -> RicettaDTO:
        if ricetta.id is None:
            raise ValueError("ID ricetta mancante per la modifica.")
        if not ricetta.titolare.strip():
            raise ValueError("Il titolare è obbligatorio.")
        if not ricetta.farmaco.strip():
            raise ValueError("Il nome del farmaco è obbligatorio.")
        if ricetta.confezioni_prescritte < 0:
            raise ValueError("Le confezioni prescritte non possono essere negative.")
        return self._repo.update_ricetta(ricetta)

    def mark_ritirato(self, ricetta_id: int, ritirato: bool = True) -> bool:
        return self._repo.set_ritirato(ricetta_id, ritirato)

    def delete_ricetta(self, ricetta_id: int) -> bool:
        return self._repo.delete_ricetta(ricetta_id)

    def get_notification_days(self, default: int = 7) -> int:
        return self._repo.get_notification_days(default=default)

    def set_notification_days(self, days: int) -> None:
        if days < 0:
            raise ValueError("I giorni di preavviso non possono essere negativi.")
        self._repo.set_notification_days(days)

    def get_notification_recipient(self, default: str = "") -> str:
        return self._repo.get_notification_recipient(default=default)

    def set_notification_recipient(self, recipient: str) -> None:
        clean = recipient.strip()
        if clean and "@" not in clean:
            raise ValueError("Inserisci un indirizzo email valido.")
        self._repo.set_notification_recipient(clean)
