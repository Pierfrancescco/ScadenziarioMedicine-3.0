"""Repository Peewee che implementa il contratto core.services.FarmaciRepository."""

from __future__ import annotations

from datetime import date

from peewee import JOIN, IntegrityError

from core.models import FarmacoDTO, RicettaDTO
from storage.database import db
from storage.models import AppSetting, Farmaco, Ricetta, Tipologia, Titolare


def _get_or_create_tipologia(nome: str) -> Tipologia | None:
    clean = nome.strip()
    if not clean:
        return None
    tipologia, _ = Tipologia.get_or_create(nome=clean)
    return tipologia


def _get_or_create_titolare(nome: str) -> Titolare:
    titolare, _ = Titolare.get_or_create(nome=nome.strip())
    return titolare


def _farmaco_to_dto(row: Farmaco) -> FarmacoDTO:
    return FarmacoDTO(
        id=row.id,
        nome=row.nome,
        mg=row.mg,
        tipologia=row.tipologia.nome if row.tipologia else "",
        quantita=row.quantita,
    )


def _ricetta_to_dto(row: Ricetta) -> RicettaDTO:
    return RicettaDTO(
        id=row.id,
        titolare=row.titolare.nome,
        farmaco=row.farmaco.nome,
        mg=row.farmaco.mg,
        quantita=row.farmaco.quantita,
        confezioni_prescritte=row.confezioni_prescritte,
        tipologia=row.farmaco.tipologia.nome if row.farmaco.tipologia else "",
        ultima_ricetta=row.ultima_ricetta,
        prossima_ricetta=row.prossima_ricetta,
        ritirato=bool(row.ritirato),
        ricetta=row.ricetta,
        ultima_notifica_inviata=row.ultima_notifica_inviata,
    )


class PeeweeFarmaciRepository:
    """Implementazione SQLite/Peewee delle operazioni sui farmaci e sulle ricette."""

    def list_titolari(self) -> list[str]:
        return [t.nome for t in Titolare.select().order_by(Titolare.nome)]

    def get_titolare_pdf_dir(self, titolare: str) -> str:
        clean = titolare.strip()
        if not clean:
            return ""
        row = Titolare.get_or_none(Titolare.nome == clean)
        return (row.cartella_pdf or "").strip() if row is not None else ""

    def set_titolare_pdf_dir(self, titolare: str, folder: str) -> str:
        clean_name = titolare.strip()
        if not clean_name:
            raise ValueError("Seleziona o inserisci prima il nome del titolare.")
        clean_folder = folder.strip()
        with db.atomic():
            row = _get_or_create_titolare(clean_name)
            row.cartella_pdf = clean_folder
            row.save()
            return row.cartella_pdf

    def list_tipologie(self) -> list[str]:
        return [t.nome for t in Tipologia.select().order_by(Tipologia.nome)]

    def list_farmaci(self) -> list[FarmacoDTO]:
        query = Farmaco.select(Farmaco, Tipologia).join(Tipologia, join_type=JOIN.LEFT_OUTER).order_by(Farmaco.nome)
        return [_farmaco_to_dto(row) for row in query]

    def upsert_farmaco(self, farmaco: FarmacoDTO) -> FarmacoDTO:
        with db.atomic():
            tipologia_obj = _get_or_create_tipologia(farmaco.tipologia)
            obj, _ = Farmaco.get_or_create(
                nome=farmaco.nome.strip(),
                mg=farmaco.mg.strip(),
                tipologia=tipologia_obj,
                quantita=farmaco.quantita.strip(),
            )
            return _farmaco_to_dto(obj)

    def update_farmaco(self, farmaco: FarmacoDTO) -> FarmacoDTO:
        if farmaco.id is None:
            raise ValueError("ID farmaco mancante.")
        with db.atomic():
            row = Farmaco.get_or_none(Farmaco.id == farmaco.id)
            if row is None:
                raise ValueError(f"Farmaco con id={farmaco.id} non trovato.")
            row.nome = farmaco.nome.strip()
            row.mg = farmaco.mg.strip()
            row.tipologia = _get_or_create_tipologia(farmaco.tipologia)
            row.quantita = farmaco.quantita.strip()
            try:
                row.save()
            except IntegrityError as exc:
                raise ValueError("Esiste già un farmaco identico in elenco.") from exc
            return _farmaco_to_dto(row)

    def delete_farmaco(self, farmaco_id: int) -> bool:
        with db.atomic():
            try:
                deleted = Farmaco.delete().where(Farmaco.id == farmaco_id).execute()
                return deleted > 0
            except IntegrityError as exc:
                raise ValueError(
                    "Impossibile eliminare il farmaco perché è collegato ad almeno una ricetta."
                ) from exc

    def list_ricette(self, titolare: str | None = None) -> list[RicettaDTO]:
        query = (
            Ricetta.select(Ricetta, Titolare, Farmaco, Tipologia)
            .join(Titolare)
            .switch(Ricetta)
            .join(Farmaco)
            .join(Tipologia, join_type=JOIN.LEFT_OUTER)
        )
        if titolare:
            query = query.where(Titolare.nome == titolare.strip())
        query = query.order_by(Ricetta.prossima_ricetta.asc(), Titolare.nome.asc())
        return [_ricetta_to_dto(row) for row in query]

    def create_ricetta(self, ricetta: RicettaDTO) -> RicettaDTO:
        with db.atomic():
            titolare_obj = _get_or_create_titolare(ricetta.titolare)
            tipologia_obj = _get_or_create_tipologia(ricetta.tipologia)
            farmaco_obj, _ = Farmaco.get_or_create(
                nome=ricetta.farmaco.strip(),
                mg=ricetta.mg.strip(),
                tipologia=tipologia_obj,
                quantita=ricetta.quantita.strip(),
            )
            row = Ricetta.create(
                titolare=titolare_obj,
                farmaco=farmaco_obj,
                confezioni_prescritte=ricetta.confezioni_prescritte,
                ultima_ricetta=ricetta.ultima_ricetta,
                prossima_ricetta=ricetta.prossima_ricetta,
                ritirato=ricetta.ritirato,
                ricetta=ricetta.ricetta.strip(),
            )
            return _ricetta_to_dto(row)

    def update_ricetta(self, ricetta: RicettaDTO) -> RicettaDTO:
        if ricetta.id is None:
            raise ValueError("ID ricetta mancante.")
        with db.atomic():
            row = Ricetta.get_or_none(Ricetta.id == ricetta.id)
            if row is None:
                raise ValueError(f"Ricetta con id={ricetta.id} non trovata.")
            titolare_obj = _get_or_create_titolare(ricetta.titolare)
            tipologia_obj = _get_or_create_tipologia(ricetta.tipologia)
            farmaco_obj, _ = Farmaco.get_or_create(
                nome=ricetta.farmaco.strip(),
                mg=ricetta.mg.strip(),
                tipologia=tipologia_obj,
                quantita=ricetta.quantita.strip(),
            )
            if row.prossima_ricetta != ricetta.prossima_ricetta:
                row.ultima_notifica_inviata = None
            row.titolare = titolare_obj
            row.farmaco = farmaco_obj
            row.confezioni_prescritte = ricetta.confezioni_prescritte
            row.ultima_ricetta = ricetta.ultima_ricetta
            row.prossima_ricetta = ricetta.prossima_ricetta
            row.ritirato = ricetta.ritirato
            row.ricetta = ricetta.ricetta.strip()
            row.save()
            return _ricetta_to_dto(row)

    def set_ritirato(self, ricetta_id: int, ritirato: bool) -> bool:
        with db.atomic():
            updated = Ricetta.update(ritirato=ritirato).where(Ricetta.id == ricetta_id).execute()
            return updated > 0

    def delete_ricetta(self, ricetta_id: int) -> bool:
        with db.atomic():
            deleted = Ricetta.delete().where(Ricetta.id == ricetta_id).execute()
            return deleted > 0

    def mark_notified(self, ricetta_ids: list[int], sent_on: date) -> int:
        if not ricetta_ids:
            return 0
        with db.atomic():
            return (
                Ricetta.update(ultima_notifica_inviata=sent_on)
                .where(Ricetta.id.in_(ricetta_ids))
                .execute()
            )

    def get_notification_days(self, default: int = 7) -> int:
        row = AppSetting.get_or_none(AppSetting.key == "notification_days_before")
        if row is None:
            return default
        try:
            return int(row.value)
        except ValueError:
            return default

    def set_notification_days(self, days: int) -> None:
        with db.atomic():
            row, created = AppSetting.get_or_create(
                key="notification_days_before",
                defaults={"value": str(days)},
            )
            if not created:
                row.value = str(days)
                row.save()

    def get_notification_recipient(self, default: str = "") -> str:
        row = AppSetting.get_or_none(AppSetting.key == "notification_recipient")
        if row is None or not row.value.strip():
            return default
        return row.value.strip()

    def set_notification_recipient(self, recipient: str) -> None:
        with db.atomic():
            row, created = AppSetting.get_or_create(
                key="notification_recipient",
                defaults={"value": recipient.strip()},
            )
            if not created:
                row.value = recipient.strip()
                row.save()
