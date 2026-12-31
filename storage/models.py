"""Modelli Peewee per SQLite (tab Farmaci: Titolare, Tipologia, Farmaco, Ricetta)."""

from __future__ import annotations

from peewee import (
    BooleanField,
    CharField,
    DateField,
    DateTimeField,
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
    cartella_pdf = CharField(default="", max_length=512)
    cartella_analisi_pdf = CharField(default="", max_length=512)
    cartella_visite_pdf = CharField(default="", max_length=512)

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


class Esame(BaseModel):
    """Categoria/metodica di esame clinico o strumentale (da Esami.csv)."""

    categoria = CharField(unique=True, max_length=120)

    class Meta:
        table_name = "esami"


class Zona(BaseModel):
    """Topografia anatomica (da Zone.csv: Macro-Area e Distretto Specifico)."""

    macro_area = CharField(max_length=120)
    distretto_specifico = CharField(max_length=160)

    class Meta:
        table_name = "zone"
        indexes = ((("macro_area", "distretto_specifico"), True),)


class Analisi(BaseModel):
    """Richieste ed esiti delle analisi mediche (tab Analisi)."""

    titolare = ForeignKeyField(Titolare, backref="analisi", on_delete="RESTRICT")
    prescrizione = CharField(default="", max_length=512)
    esame = ForeignKeyField(Esame, backref="analisi", on_delete="RESTRICT")
    zona = ForeignKeyField(Zona, backref="analisi", null=True, on_delete="SET NULL")
    specifico = CharField(default="", max_length=200)
    struttura = CharField(default="", max_length=200)
    data_prescrizione = DateField(null=True)
    data_appuntamento = DateTimeField(null=True)
    esito = CharField(default="", max_length=512)
    annullata = BooleanField(default=False)
    notifiche_inviate = CharField(default="", max_length=255)

    class Meta:
        table_name = "analisi"


class Specialita(BaseModel):
    """Specialità medica per la tab Visite (es. Cardiologia, Ortopedia...)."""

    nome = CharField(unique=True, max_length=120)

    class Meta:
        table_name = "specialita"


class Visita(BaseModel):
    """Visite specialistiche (tab Visite)."""

    titolare = ForeignKeyField(Titolare, backref="visite", on_delete="RESTRICT")
    specialita = ForeignKeyField(Specialita, backref="visite", on_delete="RESTRICT")
    medico = CharField(default="", max_length=160)
    struttura = CharField(default="", max_length=200)
    motivo = CharField(default="", max_length=255)
    data_prescrizione = DateField(null=True)
    data_appuntamento = DateTimeField(null=True)
    prescrizione = CharField(default="", max_length=512)
    referto = CharField(default="", max_length=512)
    annullata = BooleanField(default=False)
    notifiche_inviate = CharField(default="", max_length=255)

    class Meta:
        table_name = "visite"
