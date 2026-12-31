"""Repository Peewee per la gestione di Esami, Zone e Analisi."""

from __future__ import annotations

from peewee import JOIN

from core.analisi_notifications import format_sent_tags, parse_sent_tags
from core.models import AnalisiDTO, ZonaDTO
from storage.database import db
from storage.models import Analisi, Esame, Titolare, Zona


def _get_or_create_titolare(nome: str) -> Titolare:
    obj, _ = Titolare.get_or_create(nome=nome.strip())
    return obj


def _get_or_create_esame(categoria: str) -> Esame:
    obj, _ = Esame.get_or_create(categoria=categoria.strip())
    return obj


def _get_or_create_zona(macro_area: str, specifico: str) -> Zona | None:
    macro = macro_area.strip()
    if not macro:
        return None
    dist = specifico.strip()
    existing = Zona.get_or_none(
        (Zona.macro_area == macro) & (Zona.distretto_specifico == dist)
    )
    if existing is not None:
        return existing
    if dist:
        # Cerca se esiste la macro_area con distretto case-insensitive
        for candidate in Zona.select().where(Zona.macro_area == macro):
            if candidate.distretto_specifico.strip().lower() == dist.lower():
                return candidate
    obj, _ = Zona.get_or_create(macro_area=macro, distretto_specifico=dist)
    return obj


def _analisi_to_dto(row: Analisi) -> AnalisiDTO:
    zona_name = row.zona.macro_area if row.zona else ""
    spec_name = row.specifico or (row.zona.distretto_specifico if row.zona else "")
    return AnalisiDTO(
        id=row.id,
        titolare=row.titolare.nome,
        prescrizione=row.prescrizione,
        esame=row.esame.categoria,
        zona=zona_name,
        specifico=spec_name,
        struttura=row.struttura or "",
        data_prescrizione=row.data_prescrizione,
        data_appuntamento=row.data_appuntamento,
        esito=row.esito,
        annullata=bool(row.annullata),
        notifiche_inviate=row.notifiche_inviate or "",
    )


class PeeweeAnalisiRepository:
    """Implementazione SQLite/Peewee delle operazioni per la tab Analisi."""

    def list_titolari(self) -> list[str]:
        return [t.nome for t in Titolare.select().order_by(Titolare.nome)]

    def get_titolare_pdf_dir(self, titolare: str) -> str:
        clean = titolare.strip()
        if not clean:
            return ""
        row = Titolare.get_or_none(Titolare.nome == clean)
        return (row.cartella_analisi_pdf or "").strip() if row is not None else ""

    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str:
        clean_name = titolare.strip()
        if not clean_name:
            raise ValueError("Seleziona o inserisci prima il nome del titolare.")
        clean_folder = folder.strip()
        with db.atomic():
            row = _get_or_create_titolare(clean_name)
            row.cartella_analisi_pdf = clean_folder
            row.save()
            return row.cartella_analisi_pdf

    def list_esami(self) -> list[str]:
        return [e.categoria for e in Esame.select().order_by(Esame.categoria)]

    def list_zone(self) -> list[ZonaDTO]:
        query = Zona.select().order_by(Zona.macro_area, Zona.distretto_specifico)
        return [
            ZonaDTO(id=z.id, macro_area=z.macro_area, distretto_specifico=z.distretto_specifico)
            for z in query
        ]

    def add_esame(self, categoria: str) -> str:
        with db.atomic():
            obj, _ = Esame.get_or_create(categoria=categoria.strip())
            return obj.categoria

    def rename_esame(self, old_categoria: str, new_categoria: str) -> str:
        clean_new = new_categoria.strip()
        with db.atomic():
            old_row = Esame.get_or_none(Esame.categoria == old_categoria)
            if old_row is None:
                obj, _ = Esame.get_or_create(categoria=clean_new)
                return obj.categoria
            existing_new = Esame.get_or_none(Esame.categoria == clean_new)
            if existing_new is not None and existing_new.id != old_row.id:
                Analisi.update(esame=existing_new).where(Analisi.esame == old_row).execute()
                old_row.delete_instance()
                return existing_new.categoria
            old_row.categoria = clean_new
            old_row.save()
            return old_row.categoria

    def add_zona(self, macro_area: str, distretto_specifico: str = "") -> ZonaDTO:
        with db.atomic():
            obj, _ = Zona.get_or_create(
                macro_area=macro_area.strip(),
                distretto_specifico=distretto_specifico.strip(),
            )
            return ZonaDTO(id=obj.id, macro_area=obj.macro_area, distretto_specifico=obj.distretto_specifico)

    def rename_macro_area(self, old_macro: str, new_macro: str) -> str:
        clean_new = new_macro.strip()
        with db.atomic():
            for row in list(Zona.select().where(Zona.macro_area == old_macro)):
                existing_target = Zona.get_or_none(
                    (Zona.macro_area == clean_new) & (Zona.distretto_specifico == row.distretto_specifico)
                )
                if existing_target is not None and existing_target.id != row.id:
                    Analisi.update(zona=existing_target).where(Analisi.zona == row).execute()
                    row.delete_instance()
                else:
                    row.macro_area = clean_new
                    row.save()
            return clean_new

    def rename_distretto(self, macro_area: str, old_distretto: str, new_distretto: str) -> str:
        clean_macro = macro_area.strip()
        clean_new = new_distretto.strip()
        with db.atomic():
            old_row = Zona.get_or_none(
                (Zona.macro_area == clean_macro) & (Zona.distretto_specifico == old_distretto)
            )
            if old_row is None:
                Zona.get_or_create(macro_area=clean_macro, distretto_specifico=clean_new)
                return clean_new
            existing_target = Zona.get_or_none(
                (Zona.macro_area == clean_macro) & (Zona.distretto_specifico == clean_new)
            )
            if existing_target is not None and existing_target.id != old_row.id:
                Analisi.update(zona=existing_target, specifico=clean_new).where(Analisi.zona == old_row).execute()
                old_row.delete_instance()
                return clean_new
            old_row.distretto_specifico = clean_new
            old_row.save()
            Analisi.update(specifico=clean_new).where(Analisi.zona == old_row).execute()
            return clean_new

    def list_analisi(self, titolare: str | None = None) -> list[AnalisiDTO]:
        query = (
            Analisi.select(Analisi, Titolare, Esame, Zona)
            .join(Titolare)
            .switch(Analisi)
            .join(Esame)
            .switch(Analisi)
            .join(Zona, join_type=JOIN.LEFT_OUTER)
        )
        if titolare:
            query = query.where(Titolare.nome == titolare.strip())
        return [_analisi_to_dto(row) for row in query]

    def create_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO:
        with db.atomic():
            titolare_obj = _get_or_create_titolare(analisi.titolare)
            esame_obj = _get_or_create_esame(analisi.esame)
            zona_obj = _get_or_create_zona(analisi.zona, analisi.specifico)
            row = Analisi.create(
                titolare=titolare_obj,
                prescrizione=analisi.prescrizione.strip(),
                esame=esame_obj,
                zona=zona_obj,
                specifico=analisi.specifico.strip(),
                struttura=analisi.struttura.strip(),
                data_prescrizione=analisi.data_prescrizione,
                data_appuntamento=analisi.data_appuntamento,
                esito=analisi.esito.strip(),
                annullata=analisi.annullata,
                notifiche_inviate=analisi.notifiche_inviate.strip(),
            )
            return _analisi_to_dto(row)

    def update_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO:
        if analisi.id is None:
            raise ValueError("ID analisi mancante.")
        with db.atomic():
            row = Analisi.get_or_none(Analisi.id == analisi.id)
            if row is None:
                raise ValueError(f"Analisi con id={analisi.id} non trovata.")
            tags = parse_sent_tags(row.notifiche_inviate or "")
            if row.data_appuntamento != analisi.data_appuntamento:
                tags -= {"conferma", "30g", "10g", "5g", "0g"}
            if bool(row.annullata) and not analisi.annullata:
                tags.discard("annullata")

            row.titolare = _get_or_create_titolare(analisi.titolare)
            row.prescrizione = analisi.prescrizione.strip()
            row.esame = _get_or_create_esame(analisi.esame)
            row.zona = _get_or_create_zona(analisi.zona, analisi.specifico)
            row.specifico = analisi.specifico.strip()
            row.struttura = analisi.struttura.strip()
            row.data_prescrizione = analisi.data_prescrizione
            row.data_appuntamento = analisi.data_appuntamento
            row.esito = analisi.esito.strip()
            row.annullata = analisi.annullata
            row.notifiche_inviate = format_sent_tags(tags)
            row.save()
            return _analisi_to_dto(row)

    def delete_analisi(self, analisi_id: int) -> bool:
        with db.atomic():
            deleted = Analisi.delete().where(Analisi.id == analisi_id).execute()
            return deleted > 0

    def mark_analisi_notified(self, analisi_id: int, tags: set[str]) -> bool:
        with db.atomic():
            updated = (
                Analisi.update(notifiche_inviate=format_sent_tags(tags))
                .where(Analisi.id == analisi_id)
                .execute()
            )
            return updated > 0
