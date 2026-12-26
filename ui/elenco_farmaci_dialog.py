"""Controller PyQt6 per il dialog ui/elenco-farmaci.ui."""

from __future__ import annotations

from PyQt6 import QtCore, QtWidgets

from core.config import AppConfig
from core.models import FarmacoDTO
from core.services import FarmaciService
from ui.ui_loader import load_ui_safe


class ElencoFarmaciDialog(QtWidgets.QDialog):
    """Dialog per visualizzare, modificare inline ed eliminare farmaci in elenco."""

    def __init__(
        self,
        service: FarmaciService,
        config: AppConfig,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = service
        self._config = config
        self.changed = False

        ui_path = self._config.base_dir / "ui" / "elenco-farmaci.ui"
        load_ui_safe(ui_path, self)

        self._configure_table()
        self._connect_signals()
        self.refresh_table()

    def _configure_table(self) -> None:
        self.tableWidgetElencoFarmaci.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tableWidgetElencoFarmaci.setSelectionMode(
            QtWidgets.QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tableWidgetElencoFarmaci.horizontalHeader().setStretchLastSection(True)

    def _connect_signals(self) -> None:
        self.buttonModifica.clicked.connect(self._on_modifica)
        self.buttonElimina.clicked.connect(self._on_elimina)
        self.buttonEsci.clicked.connect(self.accept)

    def refresh_table(self) -> None:
        farmaci = self._service.list_farmaci()
        self.tableWidgetElencoFarmaci.setRowCount(len(farmaci))
        for row_idx, item in enumerate(farmaci):
            values = [item.nome, item.mg, item.tipologia, item.quantita]
            for col_idx, text in enumerate(values):
                cell = QtWidgets.QTableWidgetItem(text)
                if col_idx == 0 and item.id is not None:
                    cell.setData(QtCore.Qt.ItemDataRole.UserRole, item.id)
                self.tableWidgetElencoFarmaci.setItem(row_idx, col_idx, cell)
        self.tableWidgetElencoFarmaci.resizeColumnsToContents()

    def _selected_row_and_id(self) -> tuple[int, int] | None:
        row = self.tableWidgetElencoFarmaci.currentRow()
        if row < 0:
            return None
        first_cell = self.tableWidgetElencoFarmaci.item(row, 0)
        if first_cell is None:
            return None
        farmaco_id = first_cell.data(QtCore.Qt.ItemDataRole.UserRole)
        if farmaco_id is None:
            return None
        return row, int(farmaco_id)

    def _cell_text(self, row: int, col: int) -> str:
        item = self.tableWidgetElencoFarmaci.item(row, col)
        return item.text().strip() if item is not None else ""

    def _on_modifica(self) -> None:
        selected = self._selected_row_and_id()
        if selected is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona una riga da modificare.")
            return
        row, farmaco_id = selected
        dto = FarmacoDTO(
            id=farmaco_id,
            nome=self._cell_text(row, 0),
            mg=self._cell_text(row, 1),
            tipologia=self._cell_text(row, 2),
            quantita=self._cell_text(row, 3),
        )
        try:
            self._service.update_farmaco(dto)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Errore modifica", str(exc))
            self.refresh_table()
            return
        self.changed = True
        self.refresh_table()
        QtWidgets.QMessageBox.information(self, "Salvato", "Farmaco aggiornato correttamente.")

    def _on_elimina(self) -> None:
        selected = self._selected_row_and_id()
        if selected is None:
            QtWidgets.QMessageBox.information(self, "Selezione richiesta", "Seleziona una riga da eliminare.")
            return
        row, farmaco_id = selected
        nome = self._cell_text(row, 0)
        reply = QtWidgets.QMessageBox.question(
            self,
            "Conferma eliminazione",
            f"Vuoi eliminare definitivamente il farmaco '{nome}'?",
            QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No,
        )
        if reply != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        try:
            self._service.delete_farmaco(farmaco_id)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Impossibile eliminare", str(exc))
            return
        self.changed = True
        self.refresh_table()
