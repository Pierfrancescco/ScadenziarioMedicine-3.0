"""Test unitari per gestione errori, configurazione corrotta, .ui mancanti, PDF e credenziali."""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6 import QtWidgets

from core.attachments import archive_pdf
from core.config import load_config
from core.ignore_list import load_ignored_farmaci, save_ignored_farmaci
from core.notifications import load_smtp_settings, save_smtp_credentials
from core.services import parse_date_flexible
from storage.database import backup_database, db, init_database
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
        self.assertEqual(loaded.app_password, "abcdefghijklmnop")
        self.assertEqual(loaded.recipient, "dest@example.com")

        with self.assertRaises(ValueError):
            save_smtp_credentials(
                env_path=env_file,
                user="mittente@gmail.com",
                app_password="short",
            )
        with self.assertRaises(ValueError):
            save_smtp_credentials(
                env_path=env_file,
                user="non-una-email",
                app_password="abcdefghijklmnop",
            )
        with self.assertRaises(ValueError):
            save_smtp_credentials(
                env_path=env_file,
                user="mittente@gmail.com\nINJECTED=1",
                app_password="abcdefghijklmnop",
            )

    def test_malformed_dotenv_falls_back_safely(self) -> None:
        env_file = self.tmp_dir / ".env"
        env_file.write_text("SMTP_PORT=abc\nNOTIFY_DAYS_BEFORE=xyz\nSMTP_USER=test@gmail.com\n", encoding="utf-8")
        loaded = load_smtp_settings(env_file)
        self.assertEqual(loaded.port, 465)
        self.assertEqual(loaded.days_before, 7)
        self.assertEqual(loaded.user, "test@gmail.com")

    def test_wal_safe_backup_and_edge_cases(self) -> None:
        db_file = self.tmp_dir / "wal_test.db"
        init_database(db_file)
        repo = PeeweeFarmaciRepository()
        repo.set_notification_recipient("wal@example.com")

        backup_file = backup_database(db_file, self.tmp_dir / "backups")
        self.assertIsNotNone(backup_file)
        assert backup_file is not None
        conn = sqlite3.connect(str(backup_file))
        try:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?",
                ("notification_recipient",),
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual(row, ("wal@example.com",))

        # archive_pdf non deve accettare path traversal relativo fuori target_dir
        target_dir = self.tmp_dir / "pdf" / "prescrizioni"
        target_dir.mkdir(parents=True)
        outside = self.tmp_dir / "pdf" / "esterno.pdf"
        outside.write_bytes(b"%PDF-1.4")
        with self.assertRaises(ValueError):
            archive_pdf("../esterno.pdf", target_dir)

        # farmaci-ignore.csv con virgola nel nome
        ignore_csv = self.tmp_dir / "farmaci-ignore.csv"
        save_ignored_farmaci(ignore_csv, {"ASPIRINA, 100MG", "CARDURA"})
        self.assertEqual(load_ignored_farmaci(ignore_csv), {"ASPIRINA, 100MG", "CARDURA"})

        # parse_date_flexible(datetime) restituisce date puro
        parsed = parse_date_flexible(datetime(2026, 5, 10, 14, 30))
        self.assertEqual(parsed, date(2026, 5, 10))
        self.assertIs(type(parsed), date)

    def test_resource_path_prefers_local_then_bundle(self) -> None:
        import sys
        from unittest.mock import patch

        cfg = load_config(base_dir=self.tmp_dir)
        fake_bundle = self.tmp_dir / "bundle"
        (fake_bundle / "ui").mkdir(parents=True)
        bundled_ui = fake_bundle / "ui" / "main.ui"
        bundled_ui.write_text("<ui/>", encoding="utf-8")

        with patch.object(sys, "_MEIPASS", str(fake_bundle), create=True):
            self.assertEqual(cfg.resource_path("ui", "main.ui"), bundled_ui.resolve())
            local_ui = self.tmp_dir / "ui" / "main.ui"
            local_ui.parent.mkdir(parents=True, exist_ok=True)
            local_ui.write_text("<ui/>", encoding="utf-8")
            self.assertEqual(cfg.resource_path("ui", "main.ui"), local_ui)

    def test_task_scheduler_command_for_python_and_frozen(self) -> None:
        import sys
        from unittest.mock import patch

        from core.task_scheduler import (
            build_notification_command,
            ensure_notification_task_registered,
        )

        # Modalità Python (venv)
        fake_pyw = self.tmp_dir / ".venv" / "Scripts" / "pythonw.exe"
        fake_pyw.parent.mkdir(parents=True)
        fake_pyw.write_bytes(b"")
        with patch.object(sys, "frozen", False, create=True):
            exe, args = build_notification_command(self.tmp_dir)
            self.assertEqual(Path(exe), fake_pyw)
            self.assertIn("notify_expirations.py", args)

        # Modalità frozen (.exe)
        fake_exe = self.tmp_dir / "ScadenziarioSalute.exe"
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(fake_exe)):
            exe, args = build_notification_command(self.tmp_dir)
            self.assertEqual(Path(exe), fake_exe.resolve())
            self.assertEqual(args, "--notify-only")

        # Se il task risulta già registrato, non esegue alcuna nuova registrazione
        with patch("core.task_scheduler.is_notification_task_registered", return_value=True), patch(
            "core.task_scheduler.subprocess.run"
        ) as mock_run:
            self.assertTrue(ensure_notification_task_registered(self.tmp_dir))
            mock_run.assert_not_called()

    def test_csv_sync_exports_all_sections_utf8_sig(self) -> None:
        from core.csv_sync import (
            export_analisi_csv,
            export_farmaci_csv,
            export_ricette_csv,
            export_visite_csv,
        )
        from core.models import AnalisiDTO, FarmacoDTO, RicettaDTO, VisitaDTO

        f_csv = self.tmp_dir / "elenco-farmaci.csv"
        r_csv = self.tmp_dir / "scadenziario.csv"
        a_csv = self.tmp_dir / "Analisi.csv"
        v_csv = self.tmp_dir / "visite.csv"

        self.assertTrue(export_farmaci_csv([FarmacoDTO("CARDURA", "2", "Compresse", "30")], f_csv))
        self.assertTrue(
            export_ricette_csv(
                [RicettaDTO("Mario", "CARDURA", "2", "30", 1, "Compresse", date(2026, 12, 1), date(2027, 1, 1), True, "r.pdf")],
                r_csv,
            )
        )
        self.assertTrue(
            export_analisi_csv(
                [AnalisiDTO("Mario", "p.pdf", "SANGUE", "SISTEMICI", "SANGUE", date(2026, 12, 1), datetime(2027, 1, 10, 8, 30), struttura="S. Luca")],
                a_csv,
            )
        )
        self.assertTrue(
            export_visite_csv(
                [VisitaDTO("Mario", "Diabetologia", "Gambero Federica", "Via del vespro", "Controllo", date(2026, 12, 1), datetime(2027, 5, 31, 17, 30))],
                v_csv,
            )
        )

        # Verifica UTF-8 BOM + contenuti
        self.assertTrue(a_csv.read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertIn("S. Luca", a_csv.read_text(encoding="utf-8-sig"))
        self.assertIn("Gambero Federica,Via del vespro", v_csv.read_text(encoding="utf-8-sig"))
        self.assertIn("Sì", r_csv.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
