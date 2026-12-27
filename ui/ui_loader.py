"""Helper condiviso per caricare in sicurezza i file .ui generati da Qt Designer."""

from __future__ import annotations

from pathlib import Path

from PyQt6 import QtWidgets, uic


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
