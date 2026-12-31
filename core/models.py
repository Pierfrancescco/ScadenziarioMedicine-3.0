"""Modelli di dominio puri (dataclass) per la gestione Farmaci e Ricette."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class FarmacoDTO:
    """Rappresenta un farmaco in anagrafica."""

    nome: str
    mg: str
    tipologia: str
    quantita: str
    id: int | None = None


@dataclass(frozen=True)
class RicettaDTO:
    """Rappresenta una riga dello scadenziario farmaci/ricette."""

    titolare: str
    farmaco: str
    mg: str
    quantita: str
    confezioni_prescritte: int
    tipologia: str
    ultima_ricetta: date | None
    prossima_ricetta: date | None
    ritirato: bool = False
    ricetta: str = ""
    ultima_notifica_inviata: date | None = None
    id: int | None = None


@dataclass(frozen=True)
class ZonaDTO:
    """Rappresenta una coppia Macro-Area / Distretto Specifico."""

    macro_area: str
    distretto_specifico: str
    id: int | None = None


@dataclass(frozen=True)
class AnalisiDTO:
    """Rappresenta una richiesta/referto di analisi medica."""

    titolare: str
    prescrizione: str
    esame: str
    zona: str
    specifico: str
    data_prescrizione: date | None
    data_appuntamento: datetime | None
    esito: str = ""
    annullata: bool = False
    notifiche_inviate: str = ""
    struttura: str = ""
    id: int | None = None


@dataclass(frozen=True)
class VisitaDTO:
    """Rappresenta una visita specialistica e il relativo referto."""

    titolare: str
    specialita: str
    medico: str
    struttura: str
    motivo: str
    data_prescrizione: date | None
    data_appuntamento: datetime | None
    prescrizione: str = ""
    referto: str = ""
    annullata: bool = False
    notifiche_inviate: str = ""
    id: int | None = None
