"""Controller PyQt6 per il dialog ui/inserisci-visita.ui."""

from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

from PyQt6 import QtCore, QtWidgets

from core.attachments import archive_pdf
from core.config import AppConfig
from core.models import VisitaDTO
from core.visite_services import VisiteService
from ui.ui_loader import TitolareFolderController, browse_pdf_file, load_ui_safe

logger = logging.getLogger(__name__)


class InserisciVisitaDialog(QtWidgets.QDialog):
    """Dialog per l'inserimento e modifica di una visita specialistica."""

    def __init__(
        self,
        service: VisiteService,
        config: AppConfig,
        visita_to_edit: VisitaDTO | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self._visita_to_edit = visita_to_edit

        ui_path = self._config.resource_path("ui", "inserisci-visita.ui")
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
            section_label="visite",
        )
        self._init_fields()
        self._connect_signals()
        if self._visita_to_edit is not None:
            self._populate_for_edit(self._visita_to_edit)

    def _init_fields(self) -> None:
        self.comboBoxTitolari.setEditable(True)
        self.comboBoxTitolari.addItems(self._service.list_titolari())

        self.comboBoxSpecialita.setEditable(True)
        self.comboBoxSpecialita.addItems(self._service.list_specialita())

        self.dateEditPrescrizione.setDate(QtCore.QDate.currentDate())
        self.dateTimeEditAppuntamento.setDateTime(QtCore.QDateTime.currentDateTime())
        self._folder_ctrl.sync()

    def _connect_signals(self) -> None:
        self.checkBoxAppuntamento.toggled.connect(self.dateTimeEditAppuntamento.setEnabled)
        self.buttonAddSpecialita.clicked.connect(self._on_add_specialita)
        self.buttonInserisciPrescrizione.clicked.connect(
            lambda: self._browse_pdf(self.lineEditPrescrizione, "prescrizioni")
        )
        self.buttonInserisciReferto.clicked.connect(
            lambda: self._browse_pdf(self.lineEditReferto, "esiti")
        )
        self.buttonAnnulla.clicked.connect(self.reject)
        self.buttonInserisci.clicked.connect(self._on_submit)

    def _on_add_specialita(self) -> None:
        text, ok = QtWidgets.QInputDialog.getText(
            self,
            "Nuova Specialità",
            "Inserisci il nome della specialità medica:",
        )
        if not ok or not text.strip():
            return
        try:
            saved, replaced = self._service.add_or_replace_specialita(text)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "Errore", str(exc))
            return
        self.comboBoxSpecialita.clear()
        self.comboBoxSpecialita.addItems(self._service.list_specialita())
        self.comboBoxSpecialita.setCurrentText(saved)
        if replaced is not None:
            QtWidgets.QMessageBox.information(
                self,
                "Specialità sostituita",
                f"La specialità esistente '{replaced}' è stata sostituita con '{saved}'.",
            )
        else:
            QtWidgets.QMessageBox.information(
                self,
                "Specialità inserita",
                f"Nuova specialità '{saved}' inserita correttamente.",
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

    def _populate_for_edit(self, visita: VisitaDTO) -> None:
        self.setWindowTitle("Modifica Visita Specialistica")
        self.labelIntestazione.setText("Modifica i dati della visita")
        self.buttonInserisci.setText("Salva modifiche")

        self.comboBoxTitolari.setCurrentText(visita.titolare)
        self._folder_ctrl.sync()
        self.comboBoxSpecialita.setCurrentText(visita.specialita)
        self.lineEditMedico.setText(visita.medico)
        self.lineEditStruttura.setText(visita.struttura)
        self.lineEditMotivo.setText(visita.motivo)

        if visita.data_prescrizione is not None:
            self.dateEditPrescrizione.setDate(
                QtCore.QDate(
                    visita.data_prescrizione.year,
                    visita.data_prescrizione.month,
                    visita.data_prescrizione.day,
                )
            )
        if visita.data_appuntamento is not None:
            self.checkBoxAppuntamento.setChecked(True)
            dt = visita.data_appuntamento
            self.dateTimeEditAppuntamento.setDateTime(
                QtCore.QDateTime(dt.year, dt.month, dt.day, dt.hour, dt.minute)
            )
        else:
            self.checkBoxAppuntamento.setChecked(False)

        self.lineEditPrescrizione.setText(visita.prescrizione)
        self.lineEditReferto.setText(visita.referto)
        self.checkBoxAnnullata.setChecked(visita.annullata)

    def _on_submit(self) -> None:
        try:
            prescrizione_pdf = archive_pdf(
                self.lineEditPrescrizione.text(),
                self._config.pdf_dir / "prescrizioni",
            )
            referto_pdf = archive_pdf(
                self.lineEditReferto.text(),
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

        dto = VisitaDTO(
            id=self._visita_to_edit.id if self._visita_to_edit is not None else None,
            titolare=self.comboBoxTitolari.currentText().strip(),
            specialita=self.comboBoxSpecialita.currentText().strip(),
            medico=self.lineEditMedico.text().strip(),
            struttura=self.lineEditStruttura.text().strip(),
            motivo=self.lineEditMotivo.text().strip(),
            data_prescrizione=data_prescr,
            data_appuntamento=data_app,
            prescrizione=prescrizione_pdf,
            referto=referto_pdf,
            annullata=self.checkBoxAnnullata.isChecked(),
        )
        try:
            if self._visita_to_edit is not None:
                self._service.update_visita(dto)
            else:
                self._service.create_visita(dto)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Dati non validi", str(exc))
            return
        except Exception as exc:
            QtWidgets.QMessageBox.critical(
                self,
                "Errore salvataggio",
                f"Impossibile salvare la visita:\n{exc}",
            )
            return
        self.accept()
