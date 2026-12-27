"""Repository Peewee per la gestione di Esami, Zone e Analisi."""

from __future__ import annotations

from peewee import JOIN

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
        data_prescrizione=row.data_prescrizione,
        data_appuntamento=row.data_appuntamento,
        esito=row.esito,
    )


class PeeweeAnalisiRepository:
    """Implementazione SQLite/Peewee delle operazioni per la tab Analisi."""

    def list_titolari(self) -> list[str]:
        return [t.nome for t in Titolare.select().order_by(Titolare.nome)]

    def list_esami(self) -> list[str]:
        return [e.categoria for e in Esame.select().order_by(Esame.categoria)]

    def list_zone(self) -> list[ZonaDTO]:
        query = Zona.select().order_by(Zona.macro_area, Zona.distretto_specifico)
        return [
            ZonaDTO(id=z.id, macro_area=z.macro_area, distretto_specifico=z.distretto_specifico)
            for z in query
        ]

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
                data_prescrizione=analisi.data_prescrizione,
                data_appuntamento=analisi.data_appuntamento,
                esito=analisi.esito.strip(),
            )
            return _analisi_to_dto(row)

    def update_analisi(self, analisi: AnalisiDTO) -> AnalisiDTO:
        if analisi.id is None:
            raise ValueError("ID analisi mancante.")
        with db.atomic():
            row = Analisi.get_or_none(Analisi.id == analisi.id)
            if row is None:
                raise ValueError(f"Analisi con id={analisi.id} non trovata.")
            row.titolare = _get_or_create_titolare(analisi.titolare)
            row.prescrizione = analisi.prescrizione.strip()
            row.esame = _get_or_create_esame(analisi.esame)
            row.zona = _get_or_create_zona(analisi.zona, analisi.specifico)
            row.specifico = analisi.specifico.strip()
            row.data_prescrizione = analisi.data_prescrizione
            row.data_appuntamento = analisi.data_appuntamento
            row.esito = analisi.esito.strip()
            row.save()
            return _analisi_to_dto(row)

    def delete_analisi(self, analisi_id: int) -> bool:
        with db.atomic():
            deleted = Analisi.delete().where(Analisi.id == analisi_id).execute()
            return deleted > 0
