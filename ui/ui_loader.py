"""Helper condivisi per il caricamento sicuro dei .ui e controlli comuni PyQt6."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable

from PyQt6 import QtWidgets, uic

logger = logging.getLogger(__name__)


def load_ui_safe(ui_path: Path, target: QtWidgets.QWidget) -> None:
    """Carica un file .ui verificandone prima l'esistenza su disco."""
    if not ui_path.is_file():
        raise FileNotFoundError(f"File interfaccia non trovato: {ui_path}")
    uic.loadUi(str(ui_path), target)


def browse_pdf_file(
    parent: QtWidgets.QWidget,
    target_edit: QtWidgets.QLineEdit,
    start_dir: Path,
    title: str = "Seleziona documento PDF",
) -> None:
    """Apre un selettore file PDF condiviso e popola ``target_edit`` se scelto."""
    initial_dir = str(start_dir if start_dir.exists() else start_dir.parent)
    file_path, _ = QtWidgets.QFileDialog.getOpenFileName(
        parent,
        title,
        initial_dir,
        "Documenti PDF (*.pdf);;Tutti i file (*.*)",
    )
    if file_path:
        target_edit.setText(file_path)


class TitolareFolderController:
    """Gestisce la cartella PDF esterna associata a ciascun titolare nei dialog."""

    def __init__(
        self,
        parent: QtWidgets.QDialog,
        combo_titolari: QtWidgets.QComboBox,
        line_edit: QtWidgets.QLineEdit,
        button_choose: QtWidgets.QPushButton,
        button_cancel: QtWidgets.QPushButton | None,
        getter: Callable[[str], str],
        setter: Callable[[str, str], str],
        fallback_browse_root: Path,
        section_label: str,
    ) -> None:
        self._parent = parent
        self._combo = combo_titolari
        self._edit = line_edit
        self._button_choose = button_choose
        self._button_cancel = button_cancel
        self._getter = getter
        self._setter = setter
        self._fallback_browse_root = fallback_browse_root
        self._section_label = section_label

        self._combo.currentTextChanged.connect(self.sync)
        self._button_choose.clicked.connect(self.choose_folder)
        self._edit.editingFinished.connect(self.on_edited)

    def sync(self, *_args: object) -> None:
        titolare = self._combo.currentText().strip()
        try:
            saved_dir = self._getter(titolare) if titolare else ""
        except Exception:
            logger.exception("Errore lettura cartella %s per titolare '%s'", self._section_label, titolare)
            saved_dir = ""
        self._edit.blockSignals(True)
        self._edit.setText(saved_dir)
        self._edit.blockSignals(False)

    def choose_folder(self) -> None:
        titolare = self._combo.currentText().strip()
        if not titolare:
            QtWidgets.QMessageBox.warning(
                self._parent,
                "Titolare mancante",
                "Seleziona o inserisci prima il nome del titolare.",
            )
            return
        current_text = self._edit.text().strip()
        current_path = Path(current_text) if current_text else None
        start_dir = (
            str(current_path)
            if current_path is not None and current_path.is_dir()
            else str(self._fallback_browse_root)
        )
        chosen = QtWidgets.QFileDialog.getExistingDirectory(
            self._parent,
            f"Seleziona cartella {self._section_label} per {titolare}",
            start_dir,
        )
        if not chosen:
            return
        self._edit.setText(chosen)
        self._save(titolare, chosen)

    def on_edited(self) -> None:
        if self._button_cancel is not None and self._button_cancel.underMouse():
            return
        titolare = self._combo.currentText().strip()
        if not titolare:
            return
        folder = self._edit.text().strip()
        if folder and not Path(folder).is_dir():
            QtWidgets.QMessageBox.warning(
                self._parent,
                "Cartella non trovata",
                f"La cartella indicata non esiste su disco:\n{folder}",
            )
            self.sync()
            return
        self._save(titolare, folder)

    def _save(self, titolare: str, folder: str) -> None:
        try:
            self._setter(titolare, folder)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self._parent, "Dati non validi", str(exc))
        except Exception as exc:
            logger.exception("Errore salvataggio cartella %s per titolare '%s'", self._section_label, titolare)
            QtWidgets.QMessageBox.critical(
                self._parent,
                "Errore database",
                f"Impossibile salvare la cartella del titolare:\n{exc}",
            )

    def resolve_start_dir(self, fallback_dir: Path) -> Path:
        configured = self._edit.text().strip()
        if configured:
            candidate = Path(configured)
            if candidate.is_dir():
                return candidate
        return fallback_dir
