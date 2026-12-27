"""Pacchetto core: configurazione, modelli di dominio e servizi puri (zero dipendenze UI/DB)."""

from core.analisi_services import AnalisiRepository, AnalisiService, parse_datetime_flexible
from core.config import AppConfig, load_config
from core.models import AnalisiDTO, FarmacoDTO, RicettaDTO, ZonaDTO
from core.services import FarmaciRepository, FarmaciService, parse_date_flexible

__all__ = [
    "AnalisiDTO",
    "AnalisiRepository",
    "AnalisiService",
    "AppConfig",
    "FarmaciRepository",
    "FarmaciService",
    "FarmacoDTO",
    "RicettaDTO",
    "ZonaDTO",
    "load_config",
    "parse_date_flexible",
    "parse_datetime_flexible",
]
