"""Test unitari per le 6 soglie di notifica Analisi e gestione annullamento."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from core.analisi_notifications import AnalisiNotificationService, format_appuntamento_it
from core.models import AnalisiDTO
from storage.analisi_repository import PeeweeAnalisiRepository
from storage.database import db, init_database


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, subject: str, body: str, recipient: str) -> None:
        self.sent.append((recipient, subject, body))


class AnalisiNotificationsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        init_database(Path(self._tmp.name) / "test.db")
        self.repo = PeeweeAnalisiRepository()
        self.sender = FakeEmailSender()
        self.service = AnalisiNotificationService(self.repo, self.sender)

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_full_lifecycle_all_6_stages_and_no_duplicates(self) -> None:
        # 1. Inserita senza appuntamento -> da_prenotare
        created = self.repo.create_analisi(
            AnalisiDTO("Mario", "p.pdf", "Risonanza Magnetica", "Arti Superiori", "Spalla", date(2026, 12, 1), None, "")
        )
        items1, _, body1 = self.service.notify_due_analisi("test@example.com", today=date(2026, 12, 2))
        self.assertEqual([i.tag for i in items1], ["da_prenotare"])
        self.assertIn("DA PRENOTARE", body1)

        # Secondo giro -> nessun duplicato
        items1b, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2026, 12, 3))
        self.assertEqual(items1b, [])

        # 2. Fissa appuntamento al 15 febbraio 2027 ore 09:30 -> conferma
        app_dt = datetime(2027, 2, 15, 9, 30)
        self.repo.update_analisi(
            AnalisiDTO(
                id=created.id,
                titolare="Mario",
                prescrizione="p.pdf",
                esame="Risonanza Magnetica",
                zona="Arti Superiori",
                specifico="Spalla",
                struttura="Policlinico",
                data_prescrizione=date(2026, 12, 1),
                data_appuntamento=app_dt,
                esito="",
            )
        )
        items2, _, body2 = self.service.notify_due_analisi("test@example.com", today=date(2026, 12, 10))
        self.assertEqual([i.tag for i in items2], ["conferma"])
        self.assertIn("15 febbraio 2027 alle ore 09:30", body2)
        self.assertIn("presso Policlinico", body2)

        # 3. 30 giorni prima -> 30g
        items3, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2027, 1, 16))
        self.assertEqual([i.tag for i in items3], ["30g"])

        # 4. 10 giorni prima -> 10g
        items4, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2027, 2, 5))
        self.assertEqual([i.tag for i in items4], ["10g"])

        # 5. 5 giorni prima -> 5g
        items5, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2027, 2, 10))
        self.assertEqual([i.tag for i in items5], ["5g"])

        # 6. Giorno stesso (alle 08:00) -> 0g
        items6, _, body6 = self.service.notify_due_analisi("test@example.com", today=date(2027, 2, 15))
        self.assertEqual([i.tag for i in items6], ["0g"])
        self.assertIn("OGGI", body6)

        # Ripetizione lo stesso giorno -> 0
        items6b, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2027, 2, 15))
        self.assertEqual(items6b, [])

    def test_cancelled_analisi_sends_single_notice_and_stops(self) -> None:
        created = self.repo.create_analisi(
            AnalisiDTO(
                "Anna",
                "p.pdf",
                "Ecografia",
                "Addome",
                "Fegato",
                date(2026, 12, 1),
                datetime(2027, 1, 20, 11, 0),
                "",
                annullata=True,
            )
        )
        items1, _, body1 = self.service.notify_due_analisi("test@example.com", today=date(2027, 1, 10))
        self.assertEqual([i.tag for i in items1], ["annullata"])
        self.assertIn("ANNULLATA", body1)
        self.assertIn(format_appuntamento_it(datetime(2027, 1, 20, 11, 0)), body1)

        # Nessuna altra notifica (neanche a 5g o 0g)
        items2, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2027, 1, 15))
        self.assertEqual(items2, [])
        items3, _, _ = self.service.notify_due_analisi("test@example.com", today=date(2027, 1, 20))
        self.assertEqual(items3, [])
        self.assertIsNotNone(created.id)


if __name__ == "__main__":
    unittest.main()
