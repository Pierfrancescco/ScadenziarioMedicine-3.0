"""Entry-point dell'applicazione Scadenziario Salute (PyQt6 + core + storage)."""

from __future__ import annotations

import sys

from PyQt6 import QtWidgets

from core.config import load_config
from core.services import FarmaciService
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository
from ui.main_window import MainWindow


def main() -> int:
    cfg = load_config()
    cfg.ensure_directories()
    init_database(cfg.db_path)

    service = FarmaciService(PeeweeFarmaciRepository())
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow(service=service, config=cfg)
    window.show()
    try:
        return app.exec()
    finally:
        if not db.is_closed():
            db.close()


if __name__ == "__main__":
    raise SystemExit(main())
