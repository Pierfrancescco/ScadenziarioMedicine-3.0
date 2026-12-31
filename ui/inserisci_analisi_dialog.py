"""Controller PyQt6 per il dialog ui/inserisci-analisi.ui."""

from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

from PyQt6 import QtCore, QtWidgets

from core.analisi_services import AnalisiService
from core.attachments import archive_pdf
from core.config import AppConfig
from core.models import AnalisiDTO
from ui.ui_loader import TitolareFolderController, browse_pdf_file, load_ui_safe

logger = logging.getLogger(__name__)


class InserisciAnalisiDialog(QtWidgets.QDialog):
    """Dialog per l'inserimento e modifica di una richiesta/esito di analisi."""

    def __init__(
        self,
        service: AnalisiService,
        config: AppConfig,
        analisi_to_edit: AnalisiDTO | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self._analisi_to_edit = analisi_to_edit

        ui_path = self._config.resource_path("ui", "inserisci-analisi.ui")
        load_ui_safe(ui_path, self)

        self._folder_ctrl = TitolareFolderController(
            parent=self,
            combo_titolari=self.comboBoxTitolari,
            line_edit=self.lineEditCartellaTitolare,
            button_choose=self.buttonCartellaTitolare,
            button_cancel=self.buttonAnnulla,
            getter=self._service.get_titolare_pdf_dir,
            setter=self._service.set_titolare_pdf_dir,
            fallback_browse_root=self._config.base_dir,
            section_label="analisi",
        )
        self._init_fields()
        self._connect_signals()
        if self._analisi_to_edit is not None:
            self._populate_for_edit(self._analisi_to_edit)

    def _init_fields(self) -> None:
        self.comboBoxTitolari.setEditable(True)
        self.comboBoxTitolari.addItems(self._service.list_titolari())

        self.comboBoxEsami.setEditable(True)
        self.comboBoxEsami.addItems(self._service.list_esami())

        self.comboBoxZone.setEditable(True)
        self.comboBoxZone.addItems(self._service.list_macro_aree())

        self.comboBoxSpecifico.setEditable(True)
        self._reload_distretti(self.comboBoxZone.currentText())

        today = QtCore.QDate.currentDate()
        self.dateEditPrescrizione.setDate(today)
        self.dateTimeEditAppuntamento.setDateTime(QtCore.QDateTime.currentDateTime())
        self._folder_ctrl.sync()

    def _reload_distretti(self, macro_area: str) -> None:
        current = self.comboBoxSpecifico.currentText()
        self.comboBoxSpecifico.blockSignals(True)
        self.comboBoxSpecifico.clear()
        self.comboBoxSpecifico.addItems(self._service.list_distretti(macro_area))
        if current:
            self.comboBoxSpecifico.setCurrentText(current)
        self.comboBoxSpecifico.blockSignals(False)

    def _connect_signals(self) -> None:
        self.comboBoxZone.currentTextChanged.connect(self._reload_distretti)
        self.checkBoxAppuntamento.toggled.connect(self.dateTimeEditAppuntamento.setEnabled)
        self.buttonAddEsame.clicked.connect(self._on_add_esame)
        self.buttonAddZona.clicked.connect(self._on_add_zona)
        self.buttonAddSpecifico.clicked.connect(self._on_add_specifico)
        self.buttonInserisciPrescrizione.clicked.connect(
            lambda: self._browse_pdf(self.lineEditPrescrizione, "prescrizioni")
        )
        self.buttonInserisciEsito.clicked.connect(
            lambda: self._browse_pdf(self.lineEditEsito, "esiti")
        )
        self.buttonAnnulla.clicked.connect(self.reject)
        self.buttonInserisci.clicked.connect(self._on_submit)

    def _on_add_esame(self) -> None:
        text, ok = QtWidgets.QInputDialog.getText(
            self,
            "Nuovo Esame",
            "Inserisci la denominazione dell'esame:",
        )
        if not ok or not text.strip():
            return
        try:
            saved, replaced = self._service.add_or_replace_esame(text)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Errore", str(exc))
            return
        self.comboBoxEsami.clear()
        self.comboBoxEsami.addItems(self._service.list_esami())
        self.comboBoxEsami.setCurrentText(saved)
        if replaced is not None:
            QtWidgets.QMessageBox.information(
                self,
                "Esame sostituito",
                f"La voce esistente '{replaced}' è stata sostituita con '{saved}'.",
            )
        else:
            QtWidgets.QMessageBox.information(
                self,
                "Esame inserito",
                f"Nuovo esame '{saved}' inserito correttamente.",
            )

    def _on_add_zona(self) -> None:
        text, ok = QtWidgets.QInputDialog.getText(
            self,
            "Nuova Zona / Apparato",
            "Inserisci il nome della Zona / Apparato:",
        )
        if not ok or not text.strip():
            return
        try:
            saved, replaced = self._service.add_or_replace_macro_area(text)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Errore", str(exc))
            return
        self.comboBoxZone.blockSignals(True)
        self.comboBoxZone.clear()
        self.comboBoxZone.addItems(self._service.list_macro_aree())
        self.comboBoxZone.setCurrentText(saved)
        self.comboBoxZone.blockSignals(False)
        self._reload_distretti(saved)
        if replaced is not None:
            QtWidgets.QMessageBox.information(
                self,
                "Zona sostituita",
                f"La zona esistente '{replaced}' è stata sostituita con '{saved}'.",
            )
        else:
            QtWidgets.QMessageBox.information(
                self,
                "Zona inserita",
                f"Nuova zona '{saved}' inserita correttamente.",
            )

    def _on_add_specifico(self) -> None:
        macro = self.comboBoxZone.currentText().strip()
        if not macro:
            QtWidgets.QMessageBox.warning(self, "Zona mancante", "Seleziona prima una Zona / Apparato.")
            return
        text, ok = QtWidgets.QInputDialog.getText(
            self,
            "Nuovo Distretto Specifico",
            f"Inserisci il distretto specifico per '{macro}':",
        )
        if not ok or not text.strip():
            return
        try:
            saved, replaced = self._service.add_or_replace_distretto(macro, text)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Errore", str(exc))
            return
        self._reload_distretti(macro)
        self.comboBoxSpecifico.setCurrentText(saved)
        if replaced is not None:
            QtWidgets.QMessageBox.information(
                self,
                "Distretto sostituito",
                f"Il distretto esistente '{replaced}' è stato sostituito con '{saved}'.",
            )
        else:
            QtWidgets.QMessageBox.information(
                self,
                "Distretto inserito",
                f"Nuovo distretto '{saved}' inserito correttamente.",
            )

    def _resolve_pdf_start_dir(self, subfolder: str) -> Path:
        return self._folder_ctrl.resolve_start_dir(self._config.pdf_dir / subfolder)

    def _browse_pdf(self, target_edit: QtWidgets.QLineEdit, subfolder: str) -> None:
        browse_pdf_file(
            self,
            target_edit,
            self._resolve_pdf_start_dir(subfolder),
            f"Seleziona PDF ({subfolder})",
        )

    def _populate_for_edit(self, analisi: AnalisiDTO) -> None:
        self.setWindowTitle("Modifica Richiesta Analisi")
        self.labelIntestazione.setText("Modifica i dati dell'analisi")
        self.buttonInserisci.setText("Salva modifiche")

        self.comboBoxTitolari.setCurrentText(analisi.titolare)
        self._folder_ctrl.sync()
        self.comboBoxEsami.setCurrentText(analisi.esame)
        self.comboBoxZone.blockSignals(True)
        self.comboBoxZone.setCurrentText(analisi.zona)
        self.comboBoxZone.blockSignals(False)
        self._reload_distretti(analisi.zona)
        self.comboBoxSpecifico.setCurrentText(analisi.specifico)
        self.lineEditStruttura.setText(analisi.struttura)

        if analisi.data_prescrizione is not None:
            self.dateEditPrescrizione.setDate(
                QtCore.QDate(
                    analisi.data_prescrizione.year,
                    analisi.data_prescrizione.month,
                    analisi.data_prescrizione.day,
                )
            )

        if analisi.data_appuntamento is not None:
            self.checkBoxAppuntamento.setChecked(True)
            dt = analisi.data_appuntamento
            self.dateTimeEditAppuntamento.setDateTime(
                QtCore.QDateTime(dt.year, dt.month, dt.day, dt.hour, dt.minute)
            )
        else:
            self.checkBoxAppuntamento.setChecked(False)

        self.lineEditPrescrizione.setText(analisi.prescrizione)
        self.lineEditEsito.setText(analisi.esito)
        self.checkBoxAnnullata.setChecked(analisi.annullata)

    def _on_submit(self) -> None:
        try:
            prescrizione_pdf = archive_pdf(
                self.lineEditPrescrizione.text(),
                self._config.pdf_dir / "prescrizioni",
            )
            esito_pdf = archive_pdf(
                self.lineEditEsito.text(),
                self._config.pdf_dir / "esiti",
            )
        except (ValueError, OSError) as exc:
            QtWidgets.QMessageBox.warning(self, "Allegato PDF non valido", str(exc))
            return

        qd_prescr = self.dateEditPrescrizione.date()
        data_prescr = date(qd_prescr.year(), qd_prescr.month(), qd_prescr.day())

        data_app: datetime | None = None
        if self.checkBoxAppuntamento.isChecked():
            qdt = self.dateTimeEditAppuntamento.dateTime()
            d = qdt.date()
            t = qdt.time()
            data_app = datetime(d.year(), d.month(), d.day(), t.hour(), t.minute())

        dto = AnalisiDTO(
            id=self._analisi_to_edit.id if self._analisi_to_edit is not None else None,
            titolare=self.comboBoxTitolari.currentText().strip(),
            prescrizione=prescrizione_pdf,
            esame=self.comboBoxEsami.currentText().strip(),
            zona=self.comboBoxZone.currentText().strip(),
            specifico=self.comboBoxSpecifico.currentText().strip(),
            struttura=self.lineEditStruttura.text().strip(),
            data_prescrizione=data_prescr,
            data_appuntamento=data_app,
            esito=esito_pdf,
            annullata=self.checkBoxAnnullata.isChecked(),
        )
        try:
            if self._analisi_to_edit is not None:
                self._service.update_analisi(dto)
            else:
                self._service.create_analisi(dto)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Dati non validi", str(exc))
            return
        except Exception as exc:
            QtWidgets.QMessageBox.critical(
                self,
                "Errore salvataggio",
                f"Impossibile salvare l'analisi:\n{exc}",
            )
            return
        self.accept()
