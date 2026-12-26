"""Modelli Peewee per SQLite (tab Farmaci: Titolare, Tipologia, Farmaco, Ricetta)."""

from __future__ import annotations

from peewee import (
    BooleanField,
    CharField,
    DateField,
    ForeignKeyField,
    IntegerField,
    Model,
)

from storage.database import db


class BaseModel(Model):
    """Modello base collegato al database SQLite configurato."""

    class Meta:
        database = db


class Titolare(BaseModel):
    """Persona/paziente titolare di ricette o analisi."""

    nome = CharField(unique=True, max_length=120)

    class Meta:
        table_name = "titolari"


class Tipologia(BaseModel):
    """Tipologia/forma farmaceutica (es. compresse, gocce, flacone)."""

    nome = CharField(unique=True, max_length=80)

    class Meta:
        table_name = "tipologie"


class Farmaco(BaseModel):
    """Anagrafica farmaci (allineata a elenco-farmaci.csv: nome, mg, tipologia, quantita)."""

    nome = CharField(max_length=160)
    mg = CharField(default="", max_length=60)
    tipologia = ForeignKeyField(Tipologia, backref="farmaci", null=True, on_delete="SET NULL")
    quantita = CharField(default="", max_length=60)

    class Meta:
        table_name = "farmaci"
        indexes = (
            (("nome", "mg", "tipologia", "quantita"), True),
        )


class Ricetta(BaseModel):
    """Scadenziario ricette (allineato alle 10 colonne della tab Farmaci)."""

    titolare = ForeignKeyField(Titolare, backref="ricette", on_delete="RESTRICT")
    farmaco = ForeignKeyField(Farmaco, backref="ricette", on_delete="RESTRICT")
    confezioni_prescritte = IntegerField(default=1)
    ultima_ricetta = DateField(null=True)
    prossima_ricetta = DateField(null=True)
    ritirato = BooleanField(default=False)
    ricetta = CharField(default="", max_length=512)
    ultima_notifica_inviata = DateField(null=True)

    class Meta:
        table_name = "ricette"


class AppSetting(BaseModel):
    """Coppia chiave/valore per le impostazioni persistenti dell'app."""

    key = CharField(unique=True, max_length=100)
    value = CharField(default="", max_length=255)

    class Meta:
        table_name = "app_settings"
