"""Pacchetto core: configurazione, modelli di dominio e servizi puri (zero dipendenze UI/DB)."""

from core.config import AppConfig, load_config
from core.models import FarmacoDTO, RicettaDTO
from core.services import FarmaciRepository, FarmaciService, parse_date_flexible

__all__ = [
    "AppConfig",
    "FarmaciRepository",
    "FarmaciService",
    "FarmacoDTO",
    "RicettaDTO",
    "load_config",
    "parse_date_flexible",
]
