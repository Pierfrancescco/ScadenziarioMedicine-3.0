"""Test unitari per la selezione scadenze e l'invio notifiche anti-duplicato."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from core.models import RicettaDTO
from core.notifications import NotificationService, build_notification_email, select_due_ricette
from storage.database import db, init_database
from storage.repository import PeeweeFarmaciRepository


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, subject: str, body: str, recipient: str) -> None:
        self.sent.append((recipient, subject, body))


class NotificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test.db"
        init_database(self.db_path)
        self.repo = PeeweeFarmaciRepository()
        self.sender = FakeEmailSender()
        self.service = NotificationService(self.repo, self.sender)

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_select_due_within_7_days_and_no_duplicates(self) -> None:
        today = date(2026, 12, 26)
        # In scadenza tra 5 giorni -> da notificare
        self.repo.create_ricetta(
            RicettaDTO("Mario", "Tachipirina", "1000", "16", 1, "Compresse", date(2026, 12, 1), date(2026, 12, 31), False)
        )
        # Scade tra 20 giorni -> fuori soglia
        self.repo.create_ricetta(
            RicettaDTO("Mario", "Aspirina", "100", "30", 1, "Compresse", date(2026, 12, 10), date(2027, 1, 15), False)
        )
        # Gia' ritirata -> esclusa
        self.repo.create_ricetta(
            RicettaDTO("Anna", "Brufen", "600", "30", 1, "Compresse", date(2026, 12, 1), date(2026, 12, 28), True)
        )

        # Dry-run non invia e non marca
        due_dry, subj, body = self.service.notify_due_ricette("percepition@gmail.com", today=today, days_before=7, dry_run=True)
        self.assertEqual(len(due_dry), 1)
        self.assertEqual(len(self.sender.sent), 0)
        self.assertIn("Tachipirina", body)
        self.assertIn("1 ricetta", subj)

        # Invio reale: spedisce 1 email e marca ultima_notifica_inviata
        due_real, _, _ = self.service.notify_due_ricette("percepition@gmail.com", today=today, days_before=7, dry_run=False)
        self.assertEqual(len(due_real), 1)
        self.assertEqual(len(self.sender.sent), 1)

        # Secondo giro nello stesso/giorno successivo: nessuna email duplicata
        due_again, _, _ = self.service.notify_due_ricette("percepition@gmail.com", today=today, days_before=7, dry_run=False)
        self.assertEqual(len(due_again), 0)
        self.assertEqual(len(self.sender.sent), 1)

    def test_select_due_overdue_included(self) -> None:
        today = date(2026, 12, 26)
        items = [
            RicettaDTO("Mario", "FarmacoScaduto", "", "", 1, "", None, date(2026, 12, 24), False, id=1)
        ]
        due = select_due_ricette(items, today=today, days_before=7)
        self.assertEqual(len(due), 1)
        _, body = build_notification_email(due, today=today)
        self.assertIn("SCADUTA da 2 giorni", body)

    def test_notification_days_setting_persisted(self) -> None:
        self.assertEqual(self.repo.get_notification_days(default=7), 7)
        self.repo.set_notification_days(14)
        self.assertEqual(self.repo.get_notification_days(default=7), 14)
        self.repo.set_notification_days(3)
        self.assertEqual(self.repo.get_notification_days(default=7), 3)


if __name__ == "__main__":
    unittest.main()
