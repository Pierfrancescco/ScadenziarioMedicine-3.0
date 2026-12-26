"""Helper condiviso per caricare in sicurezza i file .ui generati da Qt Designer."""

from __future__ import annotations

from pathlib import Path

from PyQt6 import QtWidgets, uic


def load_ui_safe(ui_path: Path, target: QtWidgets.QWidget) -> None:
    """Carica un file .ui verificandone prima l'esistenza su disco."""
    if not ui_path.is_file():
        raise FileNotFoundError(f"File interfaccia non trovato: {ui_path}")
    uic.loadUi(str(ui_path), target)
