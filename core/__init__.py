"""Pacchetto core: configurazione, modelli di dominio e servizi puri (zero dipendenze UI/DB)."""

from core.analisi_services import AnalisiRepository, AnalisiService, parse_datetime_flexible
from core.config import AppConfig, load_config
from core.models import AnalisiDTO, FarmacoDTO, RicettaDTO, VisitaDTO, ZonaDTO
from core.services import FarmaciRepository, FarmaciService, parse_date_flexible
from core.visite_notifications import VisiteNotificationService
from core.visite_services import VisiteRepository, VisiteService

__all__ = [
    "AnalisiDTO",
    "AnalisiRepository",
    "AnalisiService",
    "AppConfig",
    "FarmaciRepository",
    "FarmaciService",
    "FarmacoDTO",
    "RicettaDTO",
    "VisitaDTO",
    "VisiteNotificationService",
    "VisiteRepository",
    "VisiteService",
    "ZonaDTO",
    "load_config",
    "parse_date_flexible",
    "parse_datetime_flexible",
]
