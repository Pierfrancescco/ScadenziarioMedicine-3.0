"""Pacchetto storage: persistenza SQLite con Peewee e importatore CSV legacy."""

from storage.analisi_repository import PeeweeAnalisiRepository
from storage.database import backup_database, db, init_database
from storage.import_legacy_csv import (
    ANALISI_HEADER,
    ELENCO_FARMACI_HEADER,
    SCADENZIARIO_HEADER,
    VISITE_HEADER,
    ImportStats,
    ensure_scadenziario_header,
    import_analisi,
    import_elenco_farmaci,
    import_esami,
    import_scadenziario,
    import_tipologie,
    import_visite,
    import_zone,
)
from storage.models import Analisi, AppSetting, Esame, Farmaco, Ricetta, Specialita, Tipologia, Titolare, Visita, Zona
from storage.repository import PeeweeFarmaciRepository
from storage.visite_repository import PeeweeVisiteRepository

__all__ = [
    "ANALISI_HEADER",
    "Analisi",
    "AppSetting",
    "ELENCO_FARMACI_HEADER",
    "Esame",
    "Farmaco",
    "ImportStats",
    "PeeweeAnalisiRepository",
    "PeeweeFarmaciRepository",
    "PeeweeVisiteRepository",
    "Ricetta",
    "SCADENZIARIO_HEADER",
    "Specialita",
    "Tipologia",
    "Titolare",
    "VISITE_HEADER",
    "Visita",
    "Zona",
    "backup_database",
    "db",
    "ensure_scadenziario_header",
    "import_analisi",
    "import_elenco_farmaci",
    "import_esami",
    "import_scadenziario",
    "import_tipologie",
    "import_visite",
    "import_zone",
    "init_database",
]
