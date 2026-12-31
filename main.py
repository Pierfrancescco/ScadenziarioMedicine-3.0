"""Entry-point dell'applicazione Scadenziario Salute (PyQt6 + core + storage)."""

from __future__ import annotations

import ctypes
import logging
import sys
from pathlib import Path
from types import TracebackType

from PyQt6 import QtGui, QtWidgets

from core.analisi_services import AnalisiService
from core.config import load_config
from core.services import FarmaciService
from core.version import __version__
from core.visite_services import VisiteService
from storage.analisi_repository import PeeweeAnalisiRepository
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository
from storage.visite_repository import PeeweeVisiteRepository
from ui.main_window import MainWindow


def _setup_logging(log_dir: Path) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "app.log"
    handlers: list[logging.Handler] = [logging.FileHandler(log_file, encoding="utf-8")]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler(sys.stderr))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def _set_windows_app_id() -> None:
    """Imposta l'AppUserModelID su Windows affinché la taskbar usi Caduceo.ico."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            f"JorgianDevelopment.ScadenziarioSalute.{__version__}"
        )
    except Exception as exc:
        logging.debug("Impossibile impostare AppUserModelID Windows: %s", exc)


def _install_exception_hook() -> None:
    def _handle_exception(
        exc_type: type[BaseException],
        exc_value: BaseException,
        exc_tb: TracebackType | None,
    ) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        logging.critical("Errore imprevisto non gestito", exc_info=(exc_type, exc_value, exc_tb))
        if QtWidgets.QApplication.instance() is not None:
            QtWidgets.QMessageBox.critical(
                None,
                "Errore imprevisto",
                f"Si è verificato un errore inatteso:\n{exc_value}\n\nControlla il file logs/app.log per i dettagli.",
            )

    sys.excepthook = _handle_exception


def main() -> int:
    if "--notify-only" in sys.argv[1:]:
        from notify_expirations import run_notifications

        return run_notifications()

    _set_windows_app_id()
    app = QtWidgets.QApplication(sys.argv)
    _install_exception_hook()

    try:
        cfg = load_config()
        cfg.ensure_directories()
        _setup_logging(cfg.log_dir)
        ico_path = cfg.resource_path("Immagini", "Icone", "Caduceo.ico")
        if ico_path.is_file():
            app.setWindowIcon(QtGui.QIcon(str(ico_path)))
        init_database(cfg.db_path)
        service = FarmaciService(PeeweeFarmaciRepository())
        analisi_service = AnalisiService(PeeweeAnalisiRepository())
        visite_service = VisiteService(PeeweeVisiteRepository())
        window = MainWindow(
            service=service,
            config=cfg,
            analisi_service=analisi_service,
            visite_service=visite_service,
        )
    except Exception as exc:
        logging.exception("Errore fatale durante l'avvio")
        QtWidgets.QMessageBox.critical(
            None,
            "Errore di avvio",
            f"Impossibile avviare Scadenziario Salute:\n{exc}",
        )
        return 1

    window.show()
    try:
        return app.exec()
    finally:
        if not db.is_closed():
            db.close()


if __name__ == "__main__":
    raise SystemExit(main())
