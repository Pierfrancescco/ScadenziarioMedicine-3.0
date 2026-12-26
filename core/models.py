"""Modelli di dominio puri (dataclass) per la gestione Farmaci e Ricette."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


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
