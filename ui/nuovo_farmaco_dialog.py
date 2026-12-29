"""Controller PyQt6 per il dialog ui/nuovo-farmaco.ui."""

from __future__ import annotations

import logging

from PyQt6 import QtWidgets

from core.config import AppConfig
from core.models import FarmacoDTO
from core.services import FarmaciService
from ui.elenco_farmaci_dialog import ElencoFarmaciDialog
from ui.ui_loader import load_ui_safe

logger = logging.getLogger(__name__)


class NuovoFarmacoDialog(QtWidgets.QDialog):
    """Dialog per inserire un nuovo farmaco in anagrafica."""

    def __init__(
        self,
        service: FarmaciService,
        config: AppConfig,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self.saved_farmaco: FarmacoDTO | None = None
        self.list_modified = False

        ui_path = self._config.resource_path("ui", "nuovo-farmaco.ui")
        load_ui_safe(ui_path, self)

        self._init_fields()
        self._connect_signals()

    def _init_fields(self) -> None:
        self.comboBoxTipologia.setEditable(True)
        self.comboBoxTipologia.clear()
        self.comboBoxTipologia.addItems(self._service.list_tipologie())

    def _connect_signals(self) -> None:
        self.buttonAggiungi.clicked.connect(self._on_aggiungi)
        self.buttonMedicineInelenco.clicked.connect(self._on_elenco)
        self.buttonEsci.clicked.connect(self.reject)

    def _on_aggiungi(self) -> None:
        try:
            self.saved_farmaco = self._service.save_farmaco(
                nome=self.lineEditNome.text(),
                mg=self.lineEditMg.text(),
                tipologia=self.comboBoxTipologia.currentText(),
                quantita=self.lineEditQuantita.text(),
            )
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Dati non validi", str(exc))
            return
        except Exception as exc:
            logger.exception("Errore salvataggio nuovo farmaco")
            QtWidgets.QMessageBox.critical(self, "Errore database", f"Impossibile salvare il farmaco:\n{exc}")
            return
        self.list_modified = True
        self.accept()

    def _on_elenco(self) -> None:
        try:
            dialog = ElencoFarmaciDialog(self._service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        dialog.exec()
        if dialog.changed:
            self.list_modified = True
            current = self.comboBoxTipologia.currentText()
            self._init_fields()
            if current:
                self.comboBoxTipologia.setCurrentText(current)
