"""Test unitari per la Tab Visite: CRUD, + Specialità e notifiche a 6 fasi + annullata."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from core.models import VisitaDTO
from core.visite_notifications import VisiteNotificationService
from core.visite_services import DEFAULT_SPECIALITA, VisiteService
from storage.database import db, init_database
from storage.import_legacy_csv import VISITE_HEADER, import_visite
from storage.visite_repository import PeeweeVisiteRepository


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, subject: str, body: str, recipient: str) -> None:
        self.sent.append((recipient, subject, body))


class VisiteTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        init_database(Path(self._tmp.name) / "test.db")
        self.repo = PeeweeVisiteRepository()
        self.service = VisiteService(self.repo)
        self.sender = FakeEmailSender()
        self.notifier = VisiteNotificationService(self.repo, self.sender)

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_default_specialita_seeded_and_smart_replace(self) -> None:
        specs = self.service.list_specialita()
        self.assertEqual(len(specs), len(DEFAULT_SPECIALITA))
        self.assertIn("Cardiologia", specs)

        saved, rep = self.service.add_or_replace_specialita("Visita Cardiologica")
        self.assertEqual(saved, "Visita Cardiologica")
        self.assertEqual(rep, "Cardiologia")

        saved_new, rep_new = self.service.add_or_replace_specialita("Angiologia")
        self.assertEqual((saved_new, rep_new), ("Angiologia", None))

    def test_visite_crud_and_6_stage_notifications_plus_cancel(self) -> None:
        v = self.service.create_visita(
            VisitaDTO(
                titolare="Mario Rossi",
                specialita="Cardiologia",
                medico="Dott. Bianchi",
                struttura="Policlinico",
                motivo="Controllo annuale",
                data_prescrizione=date(2026, 12, 1),
                data_appuntamento=None,
            )
        )
        items1, _, body1 = self.notifier.notify_due_visite("test@example.com", today=date(2026, 12, 2))
        self.assertEqual([i.tag for i in items1], ["da_prenotare"])
        self.assertIn("VISITA DA PRENOTARE", body1)
        self.assertIn("con Dott. Bianchi presso Policlinico", body1)

        # Fissa appuntamento al 15 febbraio 2027 ore 10:15
        self.service.update_visita(
            VisitaDTO(
                id=v.id,
                titolare="Mario Rossi",
                specialita="Cardiologia",
                medico="Dott. Bianchi",
                struttura="Policlinico",
                motivo="Controllo annuale",
                data_prescrizione=date(2026, 12, 1),
                data_appuntamento=datetime(2027, 2, 15, 10, 15),
            )
        )
        self.assertEqual([i.tag for i in self.notifier.notify_due_visite("t@e.com", today=date(2026, 12, 10))[0]], ["conferma"])
        self.assertEqual([i.tag for i in self.notifier.notify_due_visite("t@e.com", today=date(2027, 1, 16))[0]], ["30g"])
        self.assertEqual([i.tag for i in self.notifier.notify_due_visite("t@e.com", today=date(2027, 2, 5))[0]], ["10g"])
        self.assertEqual([i.tag for i in self.notifier.notify_due_visite("t@e.com", today=date(2027, 2, 10))[0]], ["5g"])
        self.assertEqual([i.tag for i in self.notifier.notify_due_visite("t@e.com", today=date(2027, 2, 15))[0]], ["0g"])

        # Annullamento su una nuova visita
        v2 = self.service.create_visita(
            VisitaDTO("Anna", "Oculistica", "Dott. Verdi", "Studio", "Controllo", date(2026, 12, 1), datetime(2027, 1, 20, 9, 0), annullata=True)
        )
        self.assertEqual([i.tag for i in self.notifier.notify_due_visite("t@e.com", today=date(2027, 1, 10))[0]], ["annullata"])
        self.assertEqual(self.notifier.notify_due_visite("t@e.com", today=date(2027, 1, 15))[0], [])
        self.assertTrue(self.service.delete_visita(v2.id))  # type: ignore[arg-type]

    def test_import_visite_idempotent(self) -> None:
        csv_path = Path(self._tmp.name) / "visite.csv"
        csv_path.write_text(
            ",".join(VISITE_HEADER) + "\n"
            'Mario Rossi,Diabetologia,,,"Diabete (Glicemia, Curve)",08/05/2026,,v1.pdf,,No\n'
            "Mario Rossi,Cardiologia,Dott. Rossi,Policlinico,Cuore,10/09/2026,17/09/2026 11:30,v2.pdf,,No\n",
            encoding="utf-8",
        )
        s1 = import_visite(csv_path)
        self.assertEqual((s1.processed, s1.inserted, len(s1.errors)), (2, 2, 0))
        self.assertEqual(import_visite(csv_path).inserted, 0)

    def test_titolare_visite_pdf_dir_per_user(self) -> None:
        self.assertEqual(self.service.get_titolare_pdf_dir("Mario Rossi"), "")
        self.service.set_titolare_pdf_dir("Mario Rossi", "D:/Visite/Mario")
        self.service.set_titolare_pdf_dir("Anna Bianchi", "D:/Visite/Anna")
        self.assertEqual(self.service.get_titolare_pdf_dir("Mario Rossi"), "D:/Visite/Mario")
        self.assertEqual(self.service.get_titolare_pdf_dir("Anna Bianchi"), "D:/Visite/Anna")
        with self.assertRaises(ValueError):
            self.service.set_titolare_pdf_dir("", "D:/Visite/Mario")


if __name__ == "__main__":
    unittest.main()
