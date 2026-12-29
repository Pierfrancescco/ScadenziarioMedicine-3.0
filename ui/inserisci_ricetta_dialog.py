"""Controller PyQt6 per il dialog ui/inserisci-ricetta.ui."""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

from PyQt6 import QtCore, QtWidgets

from core.attachments import archive_pdf
from core.config import AppConfig
from core.ignore_list import load_ignored_farmaci
from core.models import FarmacoDTO, RicettaDTO
from core.services import FarmaciService
from ui.elenco_farmaci_dialog import ElencoFarmaciDialog
from ui.nuovo_farmaco_dialog import NuovoFarmacoDialog
from ui.ui_loader import TitolareFolderController, browse_pdf_file, load_ui_safe

logger = logging.getLogger(__name__)


class InserisciRicettaDialog(QtWidgets.QDialog):
    """Dialog per l'inserimento di una nuova ricetta nella tab Farmaci."""

    def __init__(
        self,
        service: FarmaciService,
        config: AppConfig,
        ricetta_to_edit: RicettaDTO | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self._ricetta_to_edit = ricetta_to_edit
        self._farmaci_by_key: dict[str, FarmacoDTO] = {}

        ui_path = self._config.resource_path("ui", "inserisci-ricetta.ui")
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
            section_label="ricette",
        )
        self._init_fields()
        self._connect_signals()
        if self._ricetta_to_edit is not None:
            self._populate_for_edit(self._ricetta_to_edit)

    def _init_fields(self) -> None:
        self.comboBoxTitolari.setEditable(True)
        self.comboBoxTitolari.addItems(self._service.list_titolari())

        self._reload_tipologie()
        self._reload_farmaci()

        today = QtCore.QDate.currentDate()
        self.dateEditUltimaRicetta.setDate(today)
        self.dateEditProssimaRicetta.setDate(today.addDays(30))

        if self.comboBoxNome.count() > 0:
            self._on_farmaco_changed(self.comboBoxNome.currentText())
        self._folder_ctrl.sync()

    def _reload_tipologie(self, select_text: str | None = None) -> None:
        self.comboBoxTipologia.setEditable(True)
        self.comboBoxTipologia.clear()
        self.comboBoxTipologia.addItems(self._service.list_tipologie())
        if select_text:
            self.comboBoxTipologia.setCurrentText(select_text)

    def _reload_farmaci(self, select_farmaco: FarmacoDTO | None = None) -> None:
        previous = self.comboBoxNome.currentText()
        self.comboBoxNome.setEditable(True)
        self.comboBoxNome.blockSignals(True)
        self.comboBoxNome.clear()
        self._farmaci_by_key.clear()
        target_label: str | None = None
        ignored = load_ignored_farmaci(self._config.csv_dir / "farmaci-ignore.csv")
        editing_name = self._ricetta_to_edit.farmaco.strip().upper() if self._ricetta_to_edit else ""
        for farmaco in self._service.list_farmaci():
            if farmaco.nome.strip().upper() in ignored and farmaco.nome.strip().upper() != editing_name:
                continue
            label = f"{farmaco.nome} ({farmaco.mg})" if farmaco.mg else farmaco.nome
            self._farmaci_by_key[label] = farmaco
            self.comboBoxNome.addItem(label)
            if select_farmaco is not None and farmaco.id == select_farmaco.id:
                target_label = label
        if target_label:
            self.comboBoxNome.setCurrentText(target_label)
        elif previous in self._farmaci_by_key:
            self.comboBoxNome.setCurrentText(previous)
        self.comboBoxNome.blockSignals(False)
        if self.comboBoxNome.count() > 0:
            self._on_farmaco_changed(self.comboBoxNome.currentText())
        self._folder_ctrl.sync()

    def _connect_signals(self) -> None:
        self.comboBoxNome.currentTextChanged.connect(self._on_farmaco_changed)
        self.dateEditUltimaRicetta.dateChanged.connect(self._sync_prossima_ricetta)
        self.buttonInserisciPrescrizione.clicked.connect(self._browse_pdf)
        self.buttonAggiungiFarmacoNonInElenco.clicked.connect(self._on_nuovo_farmaco)
        self.buttonModificaFarmaco.clicked.connect(self._on_modifica_farmaco)
        self.buttonAnnulla.clicked.connect(self.reject)
        self.buttonInserisci.clicked.connect(self._on_submit)

    def _on_farmaco_changed(self, text: str) -> None:
        farmaco = self._farmaci_by_key.get(text)
        if farmaco is None:
            return
        self.lineEditMg.setText(farmaco.mg)
        self.lineEditQuantita.setText(farmaco.quantita)
        if farmaco.tipologia:
            self.comboBoxTipologia.setCurrentText(farmaco.tipologia)

    def _sync_prossima_ricetta(self, qdate: QtCore.QDate) -> None:
        self.dateEditProssimaRicetta.setDate(qdate.addDays(30))

    def _resolve_pdf_start_dir(self) -> Path:
        return self._folder_ctrl.resolve_start_dir(self._config.pdf_dir / "prescrizioni")

    def _browse_pdf(self) -> None:
        browse_pdf_file(
            self,
            self.lineEditPercorsoRicetta,
            self._resolve_pdf_start_dir(),
            "Seleziona prescrizione PDF",
        )

    def _selected_farmaco_name(self) -> str:
        raw = self.comboBoxNome.currentText().strip()
        farmaco = self._farmaci_by_key.get(raw)
        return farmaco.nome if farmaco is not None else raw

    def _on_nuovo_farmaco(self) -> None:
        try:
            dialog = NuovoFarmacoDialog(self._service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        dialog.exec()
        if dialog.list_modified or dialog.saved_farmaco is not None:
            self._reload_tipologie()
            self._reload_farmaci(select_farmaco=dialog.saved_farmaco)

    def _on_modifica_farmaco(self) -> None:
        try:
            dialog = ElencoFarmaciDialog(self._service, self._config, parent=self)
        except FileNotFoundError as exc:
            logger.exception("File .ui mancante")
            QtWidgets.QMessageBox.critical(self, "Errore interfaccia", str(exc))
            return
        dialog.exec()
        if dialog.changed:
            self._reload_tipologie()
            self._reload_farmaci()

    def _populate_for_edit(self, ricetta: RicettaDTO) -> None:
        self.setWindowTitle("Modifica Ricetta")
        self.labelIntestazione.setText("Modifica i dati della ricetta")
        self.buttonInserisci.setText("Salva modifiche")

        self.comboBoxTitolari.setCurrentText(ricetta.titolare)
        self._folder_ctrl.sync()
        farmaco_label = f"{ricetta.farmaco} ({ricetta.mg})" if ricetta.mg else ricetta.farmaco
        self.comboBoxNome.blockSignals(True)
        self.comboBoxNome.setCurrentText(farmaco_label)
        self.comboBoxNome.blockSignals(False)
        self.lineEditMg.setText(ricetta.mg)
        self.comboBoxTipologia.setCurrentText(ricetta.tipologia)
        self.lineEditQuantita.setText(ricetta.quantita)
        self.spinBoxConfezioni.setValue(max(1, ricetta.confezioni_prescritte))

        self.dateEditUltimaRicetta.blockSignals(True)
        if ricetta.ultima_ricetta is not None:
            self.dateEditUltimaRicetta.setDate(
                QtCore.QDate(ricetta.ultima_ricetta.year, ricetta.ultima_ricetta.month, ricetta.ultima_ricetta.day)
            )
        if ricetta.prossima_ricetta is not None:
            self.dateEditProssimaRicetta.setDate(
                QtCore.QDate(ricetta.prossima_ricetta.year, ricetta.prossima_ricetta.month, ricetta.prossima_ricetta.day)
            )
        self.dateEditUltimaRicetta.blockSignals(False)

        self.lineEditPercorsoRicetta.setText(ricetta.ricetta)
        self.checkBoxRitirato.setChecked(ricetta.ritirato)

    def _on_submit(self) -> None:
        ultima_qd = self.dateEditUltimaRicetta.date()
        prossima_qd = self.dateEditProssimaRicetta.date()
        raw_pdf = self.lineEditPercorsoRicetta.text().strip()
        try:
            stored_pdf = archive_pdf(raw_pdf, self._config.pdf_dir / "prescrizioni")
        except (ValueError, OSError) as exc:
            QtWidgets.QMessageBox.warning(self, "Allegato PDF non valido", str(exc))
            return

        dto = RicettaDTO(
            id=self._ricetta_to_edit.id if self._ricetta_to_edit is not None else None,
            titolare=self.comboBoxTitolari.currentText().strip(),
            farmaco=self._selected_farmaco_name(),
            mg=self.lineEditMg.text().strip(),
            quantita=self.lineEditQuantita.text().strip(),
            confezioni_prescritte=int(self.spinBoxConfezioni.value()),
            tipologia=self.comboBoxTipologia.currentText().strip(),
            ultima_ricetta=date(ultima_qd.year(), ultima_qd.month(), ultima_qd.day()),
            prossima_ricetta=date(prossima_qd.year(), prossima_qd.month(), prossima_qd.day()),
            ritirato=self.checkBoxRitirato.isChecked(),
            ricetta=stored_pdf,
        )
        try:
            if self._ricetta_to_edit is not None:
                self._service.update_ricetta(dto)
            else:
                self._service.create_ricetta(dto)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Dati non validi", str(exc))
            return
        except Exception as exc:
            QtWidgets.QMessageBox.critical(self, "Errore salvataggio", f"Impossibile salvare la ricetta:\n{exc}")
            return
        self.accept()
