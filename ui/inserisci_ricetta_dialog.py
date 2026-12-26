"""Controller PyQt6 per il dialog ui/inserisci-ricetta.ui."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from PyQt6 import QtCore, QtWidgets, uic

from core.config import AppConfig
from core.models import FarmacoDTO, RicettaDTO
from core.services import FarmaciService


class InserisciRicettaDialog(QtWidgets.QDialog):
    """Dialog per l'inserimento di una nuova ricetta nella tab Farmaci."""

    def __init__(
        self,
        service: FarmaciService,
        config: AppConfig,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self._farmaci_by_key: dict[str, FarmacoDTO] = {}

        ui_path = self._config.base_dir / "ui" / "inserisci-ricetta.ui"
        uic.loadUi(str(ui_path), self)

        self._init_fields()
        self._connect_signals()

    def _init_fields(self) -> None:
        self.comboBoxTitolari.setEditable(True)
        self.comboBoxTitolari.addItems(self._service.list_titolari())

        self.comboBoxTipologia.setEditable(True)
        self.comboBoxTipologia.addItems(self._service.list_tipologie())

        self.comboBoxNome.setEditable(True)
        for farmaco in self._service.list_farmaci():
            label = f"{farmaco.nome} ({farmaco.mg})" if farmaco.mg else farmaco.nome
            self._farmaci_by_key[label] = farmaco
            self.comboBoxNome.addItem(label)

        today = QtCore.QDate.currentDate()
        self.dateEditUltimaRicetta.setDate(today)
        self.dateEditProssimaRicetta.setDate(today.addDays(30))

        if self.comboBoxNome.count() > 0:
            self._on_farmaco_changed(self.comboBoxNome.currentText())

    def _connect_signals(self) -> None:
        self.comboBoxNome.currentTextChanged.connect(self._on_farmaco_changed)
        self.dateEditUltimaRicetta.dateChanged.connect(self._sync_prossima_ricetta)
        self.buttonInserisciPrescrizione.clicked.connect(self._browse_pdf)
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

    def _browse_pdf(self) -> None:
        start_dir = str(self._config.pdf_dir if self._config.pdf_dir.exists() else self._config.base_dir)
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Seleziona prescrizione PDF",
            start_dir,
            "Documenti PDF (*.pdf);;Tutti i file (*.*)",
        )
        if file_path:
            self.lineEditPercorsoRicetta.setText(file_path)

    def _selected_farmaco_name(self) -> str:
        raw = self.comboBoxNome.currentText().strip()
        farmaco = self._farmaci_by_key.get(raw)
        return farmaco.nome if farmaco is not None else raw

    def _on_submit(self) -> None:
        ultima_qd = self.dateEditUltimaRicetta.date()
        prossima_qd = self.dateEditProssimaRicetta.date()
        dto = RicettaDTO(
            titolare=self.comboBoxTitolari.currentText().strip(),
            farmaco=self._selected_farmaco_name(),
            mg=self.lineEditMg.text().strip(),
            quantita=self.lineEditQuantita.text().strip(),
            confezioni_prescritte=int(self.spinBoxConfezioni.value()),
            tipologia=self.comboBoxTipologia.currentText().strip(),
            ultima_ricetta=date(ultima_qd.year(), ultima_qd.month(), ultima_qd.day()),
            prossima_ricetta=date(prossima_qd.year(), prossima_qd.month(), prossima_qd.day()),
            ritirato=self.checkBoxRitirato.isChecked(),
            ricetta=self.lineEditPercorsoRicetta.text().strip(),
        )
        try:
            self._service.create_ricetta(dto)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Dati non validi", str(exc))
            return
        self.accept()
