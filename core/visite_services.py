"""Servizi di dominio e validazione per la tab Visite Specialistiche."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from core.analisi_services import find_similar_entry
from core.models import VisitaDTO

DEFAULT_SPECIALITA: tuple[str, ...] = (
    "Cardiologia",
    "Chirurgia Generale",
    "Dermatologia",
    "Diabetologia",
    "Endocrinologia",
    "Fisiatria",
    "Gastroenterologia",
    "Ginecologia",
    "Medicina Generale",
    "Nefrologia",
    "Neurologia",
    "Oculistica",
    "Oncologia",
    "Ortopedia",
    "Otorinolaringoiatria",
    "Pneumologia",
    "Reumatologia",
    "Urologia",
)


class VisiteRepository(Protocol):
    """Contratto di persistenza tra core e storage per la tab Visite."""

    def list_titolari(self) -> list[str]: ...
    def get_titolare_pdf_dir(self, titolare: str) -> str: ...
    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str: ...
    def list_specialita(self) -> list[str]: ...
    def add_specialita(self, nome: str) -> str: ...
    def rename_specialita(self, old_nome: str, new_nome: str) -> str: ...
    def list_visite(self, titolare: str | None = None) -> list[VisitaDTO]: ...
    def create_visita(self, visita: VisitaDTO) -> VisitaDTO: ...
    def update_visita(self, visita: VisitaDTO) -> VisitaDTO: ...
    def delete_visita(self, visita_id: int) -> bool: ...
    def mark_visita_notified(self, visita_id: int, tags: set[str]) -> bool: ...


class VisiteService:
    """Logica applicativa pura per la gestione delle visite specialistiche."""

    def __init__(self, repository: VisiteRepository) -> None:
        self._repo = repository

    @property
    def repository(self) -> VisiteRepository:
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

    def list_specialita(self) -> list[str]:
        return self._repo.list_specialita()

    def add_or_replace_specialita(self, new_nome: str) -> tuple[str, str | None]:
        clean = new_nome.strip()
        if not clean:
            raise ValueError("Il nome della specialità è obbligatorio.")
        existing = self._repo.list_specialita()
        match = find_similar_entry(clean, existing)
        if match is not None and match != clean:
            saved = self._repo.rename_specialita(match, clean)
            return saved, match
        saved = self._repo.add_specialita(clean)
        return saved, None

    def list_visite(
        self,
        titolare: str | None = None,
        only_pending: bool = False,
    ) -> list[VisitaDTO]:
        filtro = titolare.strip() if titolare and titolare.strip() else None
        rows = self._repo.list_visite(titolare=filtro)
        if only_pending:
            rows = [r for r in rows if not r.referto.strip() and not r.annullata]
        return sorted(
            rows,
            key=lambda v: (
                bool(v.referto.strip()) or v.annullata,
                v.data_appuntamento is None,
                v.data_appuntamento or datetime.max,
                v.data_prescrizione is None,
                -(v.data_prescrizione.toordinal() if v.data_prescrizione else 0),
                v.titolare.lower(),
            ),
        )

    def create_visita(self, visita: VisitaDTO) -> VisitaDTO:
        if not visita.titolare.strip():
            raise ValueError("Il titolare è obbligatorio.")
        if not visita.specialita.strip():
            raise ValueError("La specialità è obbligatoria.")
        return self._repo.create_visita(visita)

    def update_visita(self, visita: VisitaDTO) -> VisitaDTO:
        if visita.id is None:
            raise ValueError("ID visita mancante per la modifica.")
        if not visita.titolare.strip():
            raise ValueError("Il titolare è obbligatorio.")
        if not visita.specialita.strip():
            raise ValueError("La specialità è obbligatoria.")
        return self._repo.update_visita(visita)

    def delete_visita(self, visita_id: int) -> bool:
        return self._repo.delete_visita(visita_id)
