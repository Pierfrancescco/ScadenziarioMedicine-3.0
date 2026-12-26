"""Test unitari per gestione errori, configurazione corrotta, .ui mancanti, PDF e credenziali."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6 import QtWidgets

from core.attachments import archive_pdf
from core.config import load_config
from core.notifications import load_smtp_settings, save_smtp_credentials
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository
from ui.ui_loader import load_ui_safe


class ErrorHandlingAndAttachmentsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_corrupted_config_json_raises_clear_value_error(self) -> None:
        cfg_file = self.tmp_dir / "config.json"
        cfg_file.write_text("{json non valido", encoding="utf-8")
        with self.assertRaises(ValueError) as ctx:
            load_config(config_path=cfg_file, base_dir=self.tmp_dir)
        self.assertIn("config.json", str(ctx.exception))

    def test_missing_ui_raises_file_not_found(self) -> None:
        app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        _ = app
        widget = QtWidgets.QWidget()
        with self.assertRaises(FileNotFoundError):
            load_ui_safe(self.tmp_dir / "inesistente.ui", widget)

    def test_archive_pdf_deduplicates_and_renames(self) -> None:
        src_dir = self.tmp_dir / "downloads"
        target_dir = self.tmp_dir / "pdf" / "prescrizioni"
        src_dir.mkdir(parents=True)

        f1 = src_dir / "ricetta.pdf"
        f1.write_bytes(b"%PDF-1.4 contenuto-uno")
        name1 = archive_pdf(str(f1), target_dir)
        self.assertEqual(name1, "ricetta.pdf")
        self.assertTrue((target_dir / "ricetta.pdf").is_file())

        # Stesso contenuto -> riutilizza senza creare (1).pdf
        f1_copy = src_dir / "altra" / "ricetta.pdf"
        f1_copy.parent.mkdir()
        f1_copy.write_bytes(b"%PDF-1.4 contenuto-uno")
        self.assertEqual(archive_pdf(str(f1_copy), target_dir), "ricetta.pdf")

        # Contenuto diverso con stesso nome -> crea ricetta (1).pdf
        f2 = src_dir / "altro2" / "ricetta.pdf"
        f2.parent.mkdir()
        f2.write_bytes(b"%PDF-1.4 contenuto-due")
        name2 = archive_pdf(str(f2), target_dir)
        self.assertEqual(name2, "ricetta (1).pdf")
        self.assertTrue((target_dir / "ricetta (1).pdf").is_file())

        with self.assertRaises(ValueError):
            archive_pdf(str(src_dir / "mancante.pdf"), target_dir)

    def test_recipient_db_and_smtp_credentials_env(self) -> None:
        init_database(self.tmp_dir / "test.db")
        repo = PeeweeFarmaciRepository()
        self.assertEqual(repo.get_notification_recipient(), "")
        repo.set_notification_recipient("utente@example.com")
        self.assertEqual(repo.get_notification_recipient(), "utente@example.com")

        env_file = self.tmp_dir / ".env"
        save_smtp_credentials(
            env_path=env_file,
            user="mittente@gmail.com",
            app_password="abcd efgh ijkl mnop",
            recipient="dest@example.com",
        )
        loaded = load_smtp_settings(env_file)
        self.assertEqual(loaded.user, "mittente@gmail.com")
        self.assertEqual(loaded.app_password, "abcd efgh ijkl mnop")
        self.assertEqual(loaded.recipient, "dest@example.com")

        with self.assertRaises(ValueError):
            save_smtp_credentials(
                env_path=env_file,
                user="mittente@gmail.com",
                app_password="short",
            )


if __name__ == "__main__":
    unittest.main()
