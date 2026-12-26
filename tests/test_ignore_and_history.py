"""Test unitari per farmaci-ignore.csv, vista latest-only e Mostra Storico."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from core.ignore_list import load_ignored_farmaci, toggle_ignored_farmaco
from core.models import RicettaDTO
from core.notifications import select_due_ricette
from core.services import FarmaciService
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository


class IgnoreAndHistoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        init_database(self.tmp_dir / "test.db")
        self.service = FarmaciService(PeeweeFarmaciRepository())

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_toggle_ignore_csv_and_service_filtering(self) -> None:
        ignore_csv = self.tmp_dir / "farmaci-ignore.csv"
        self.assertEqual(load_ignored_farmaci(ignore_csv), set())

        self.assertTrue(toggle_ignored_farmaco(ignore_csv, "Jardiance"))
        self.assertEqual(load_ignored_farmaci(ignore_csv), {"JARDIANCE"})
        self.assertFalse(toggle_ignored_farmaco(ignore_csv, "JARDIANCE"))
        self.assertEqual(load_ignored_farmaci(ignore_csv), set())

    def test_latest_only_keeps_retired_and_hides_ignored(self) -> None:
        # Due ricette per lo stesso farmaco: mostra solo la piu' recente in latest_only=True
        self.service.create_ricetta(
            RicettaDTO("Mario", "Cardioaspirin", "100", "30", 1, "Compresse", date(2026, 10, 1), date(2026, 11, 1), True)
        )
        self.service.create_ricetta(
            RicettaDTO("Mario", "Cardioaspirin", "100", "30", 1, "Compresse", date(2026, 12, 1), date(2026, 12, 31), True)
        )
        # Un farmaco sospeso
        self.service.create_ricetta(
            RicettaDTO("Mario", "Jardiance", "10", "28", 1, "Compresse", date(2026, 11, 1), date(2026, 12, 28), False)
        )

        normal = self.service.list_ricette(ignored_names={"JARDIANCE"}, latest_only=True)
        self.assertEqual(len(normal), 1)
        self.assertEqual(normal[0].farmaco, "Cardioaspirin")
        self.assertEqual(normal[0].ultima_ricetta, date(2026, 12, 1))
        self.assertTrue(normal[0].ritirato)

        history = self.service.list_ricette(ignored_names=None, latest_only=False)
        self.assertEqual(len(history), 3)

        # Le notifiche escludono i farmaci ignorati
        due = select_due_ricette(history, today=date(2026, 12, 26), days_before=7, ignored_names={"JARDIANCE"})
        self.assertEqual(len(due), 0)


if __name__ == "__main__":
    unittest.main()
