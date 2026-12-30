"""Repository Peewee per la gestione di Specialità e Visite Specialistiche."""

from __future__ import annotations

from core.analisi_notifications import format_sent_tags, parse_sent_tags
from core.models import VisitaDTO
from storage.database import db
from storage.models import Specialita, Titolare, Visita


def _get_or_create_titolare(nome: str) -> Titolare:
    obj, _ = Titolare.get_or_create(nome=nome.strip())
    return obj


def _get_or_create_specialita(nome: str) -> Specialita:
    obj, _ = Specialita.get_or_create(nome=nome.strip())
    return obj


def _visita_to_dto(row: Visita) -> VisitaDTO:
    return VisitaDTO(
        id=row.id,
        titolare=row.titolare.nome,
        specialita=row.specialita.nome,
        medico=row.medico,
        struttura=row.struttura,
        motivo=row.motivo,
        data_prescrizione=row.data_prescrizione,
        data_appuntamento=row.data_appuntamento,
        prescrizione=row.prescrizione,
        referto=row.referto,
        annullata=bool(row.annullata),
        notifiche_inviate=row.notifiche_inviate or "",
    )


class PeeweeVisiteRepository:
    """Implementazione SQLite/Peewee delle operazioni per la tab Visite."""

    def list_titolari(self) -> list[str]:
        return [t.nome for t in Titolare.select().order_by(Titolare.nome)]

    def get_titolare_pdf_dir(self, titolare: str) -> str:
        clean = titolare.strip()
        if not clean:
            return ""
        row = Titolare.get_or_none(Titolare.nome == clean)
        return (row.cartella_visite_pdf or "").strip() if row is not None else ""

    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str:
        clean_name = titolare.strip()
        if not clean_name:
            raise ValueError("Seleziona o inserisci prima il nome del titolare.")
        clean_folder = folder.strip()
        with db.atomic():
            row = _get_or_create_titolare(clean_name)
            row.cartella_visite_pdf = clean_folder
            row.save()
            return row.cartella_visite_pdf

    def list_specialita(self) -> list[str]:
        return [s.nome for s in Specialita.select().order_by(Specialita.nome)]

    def add_specialita(self, nome: str) -> str:
        with db.atomic():
            obj, _ = Specialita.get_or_create(nome=nome.strip())
            return obj.nome

    def rename_specialita(self, old_nome: str, new_nome: str) -> str:
        clean_new = new_nome.strip()
        with db.atomic():
            old_row = Specialita.get_or_none(Specialita.nome == old_nome)
            if old_row is None:
                obj, _ = Specialita.get_or_create(nome=clean_new)
                return obj.nome
            existing_new = Specialita.get_or_none(Specialita.nome == clean_new)
            if existing_new is not None and existing_new.id != old_row.id:
                Visita.update(specialita=existing_new).where(Visita.specialita == old_row).execute()
                old_row.delete_instance()
                return existing_new.nome
            old_row.nome = clean_new
            old_row.save()
            return old_row.nome

    def list_visite(self, titolare: str | None = None) -> list[VisitaDTO]:
        query = Visita.select(Visita, Titolare, Specialita).join(Titolare).switch(Visita).join(Specialita)
        if titolare:
            query = query.where(Titolare.nome == titolare.strip())
        return [_visita_to_dto(row) for row in query]

    def create_visita(self, visita: VisitaDTO) -> VisitaDTO:
        with db.atomic():
            row = Visita.create(
                titolare=_get_or_create_titolare(visita.titolare),
                specialita=_get_or_create_specialita(visita.specialita),
                medico=visita.medico.strip(),
                struttura=visita.struttura.strip(),
                motivo=visita.motivo.strip(),
                data_prescrizione=visita.data_prescrizione,
                data_appuntamento=visita.data_appuntamento,
                prescrizione=visita.prescrizione.strip(),
                referto=visita.referto.strip(),
                annullata=visita.annullata,
                notifiche_inviate=visita.notifiche_inviate.strip(),
            )
            return _visita_to_dto(row)

    def update_visita(self, visita: VisitaDTO) -> VisitaDTO:
        if visita.id is None:
            raise ValueError("ID visita mancante.")
        with db.atomic():
            row = Visita.get_or_none(Visita.id == visita.id)
            if row is None:
                raise ValueError(f"Visita con id={visita.id} non trovata.")
            tags = parse_sent_tags(row.notifiche_inviate or "")
            if row.data_appuntamento != visita.data_appuntamento:
                tags -= {"conferma", "30g", "10g", "5g", "0g"}
            if bool(row.annullata) and not visita.annullata:
                tags.discard("annullata")

            row.titolare = _get_or_create_titolare(visita.titolare)
            row.specialita = _get_or_create_specialita(visita.specialita)
            row.medico = visita.medico.strip()
            row.struttura = visita.struttura.strip()
            row.motivo = visita.motivo.strip()
            row.data_prescrizione = visita.data_prescrizione
            row.data_appuntamento = visita.data_appuntamento
            row.prescrizione = visita.prescrizione.strip()
            row.referto = visita.referto.strip()
            row.annullata = visita.annullata
            row.notifiche_inviate = format_sent_tags(tags)
            row.save()
            return _visita_to_dto(row)

    def delete_visita(self, visita_id: int) -> bool:
        with db.atomic():
            deleted = Visita.delete().where(Visita.id == visita_id).execute()
            return deleted > 0

    def mark_visita_notified(self, visita_id: int, tags: set[str]) -> bool:
        with db.atomic():
            updated = (
                Visita.update(notifiche_inviate=format_sent_tags(tags))
                .where(Visita.id == visita_id)
                .execute()
            )
            return updated > 0
