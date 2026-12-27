"""Pacchetto UI (PyQt6): carica i file .ui da Qt Designer e si collega solo a core/."""

from ui.elenco_farmaci_dialog import ElencoFarmaciDialog
from ui.inserisci_analisi_dialog import InserisciAnalisiDialog
from ui.inserisci_ricetta_dialog import InserisciRicettaDialog
from ui.inserisci_visita_dialog import InserisciVisitaDialog
from ui.main_window import MainWindow
from ui.nuovo_farmaco_dialog import NuovoFarmacoDialog

__all__ = [
    "ElencoFarmaciDialog",
    "InserisciAnalisiDialog",
    "InserisciRicettaDialog",
    "InserisciVisitaDialog",
    "MainWindow",
    "NuovoFarmacoDialog",
]
