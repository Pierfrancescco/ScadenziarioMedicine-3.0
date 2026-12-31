"""Test unitari per servizi, modelli Peewee e importer CSV della Tab Analisi."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from core.analisi_services import AnalisiService, parse_datetime_flexible
from core.models import AnalisiDTO
from storage.analisi_repository import PeeweeAnalisiRepository
from storage.database import db, init_database
from storage.import_legacy_csv import import_analisi, import_esami, import_zone


class AnalisiStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        init_database(self.tmp_dir / "test.db")
        self.service = AnalisiService(PeeweeAnalisiRepository())

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_import_esami_zone_analisi_idempotent(self) -> None:
        esami_csv = self.tmp_dir / "Esami.csv"
        esami_csv.write_text("Categoria\nSangue\nRisonanza Magnetica\n", encoding="utf-8")
        s_es = import_esami(esami_csv)
        self.assertEqual((s_es.processed, s_es.inserted), (2, 2))
        self.assertEqual(import_esami(esami_csv).inserted, 0)

        zone_csv = self.tmp_dir / "Zone.csv"
        zone_csv.write_text(
            "Macro-Area;Distretto Specifico\n"
            "Arti Superiori;Spalla (DX / SX)\n"
            "Apparato Digerente;Fegato\n",
            encoding="utf-8",
        )
        s_zo = import_zone(zone_csv)
        self.assertEqual((s_zo.processed, s_zo.inserted), (2, 2))
        self.assertEqual(import_zone(zone_csv).inserted, 0)

        analisi_csv = self.tmp_dir / "Analisi.csv"
        analisi_csv.write_text(
            "titolare,prescrizione,esame,zona,specifico,data_prescrizione,data_appuntamento,esito\n"
            "Mario Rossi,p1.pdf,Risonanza Magnetica,Arti Superiori,Spalla (DX / SX),01/12/2026,15/01/2027 09:30,\n"
            "Mario Rossi,p2.pdf,Sangue,Sistemico,,02/12/2026,,esito.pdf\n",
            encoding="utf-8",
        )
        s_an = import_analisi(analisi_csv)
        self.assertEqual((s_an.processed, s_an.inserted, len(s_an.errors)), (2, 2, 0))
        self.assertEqual(import_analisi(analisi_csv).inserted, 0)

        # In cima quelle senza esito
        rows = self.service.list_analisi()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].esame, "Risonanza Magnetica")
        self.assertEqual(rows[0].esito, "")
        self.assertEqual(rows[1].esito, "esito.pdf")

    def test_crud_and_cascading_zone_filter(self) -> None:
        zone_csv = self.tmp_dir / "Zone.csv"
        zone_csv.write_text(
            "Macro-Area;Distretto Specifico\nApparato Digerente;Fegato\nApparato Digerente;Pancreas\n",
            encoding="utf-8",
        )
        import_zone(zone_csv)
        self.assertEqual(self.service.list_distretti("Apparato Digerente"), ["Fegato", "Pancreas"])

        created = self.service.create_analisi(
            AnalisiDTO(
                titolare="Anna Bianchi",
                prescrizione="p.pdf",
                esame="Ecografia",
                zona="Apparato Digerente",
                specifico="Fegato",
                data_prescrizione=date(2026, 12, 10),
                data_appuntamento=datetime(2027, 1, 20, 10, 0),
                esito="",
            )
        )
        updated = self.service.update_analisi(
            AnalisiDTO(
                id=created.id,
                titolare="Anna Bianchi",
                prescrizione="p.pdf",
                esame="Ecografia",
                zona="Apparato Digerente",
                specifico="Fegato",
                data_prescrizione=date(2026, 12, 10),
                data_appuntamento=datetime(2027, 1, 20, 10, 0),
                esito="referto.pdf",
            )
        )
        self.assertEqual(updated.esito, "referto.pdf")
        self.assertEqual(len(self.service.list_analisi(only_pending=True)), 0)
        self.assertTrue(self.service.delete_analisi(created.id))  # type: ignore[arg-type]

    def test_parse_datetime_flexible(self) -> None:
        self.assertEqual(parse_datetime_flexible("15/01/2027 09:30"), datetime(2027, 1, 15, 9, 30))
        self.assertEqual(parse_datetime_flexible("15/01/2027"), datetime(2027, 1, 15, 0, 0))
        self.assertIsNone(parse_datetime_flexible(""))

    def test_add_or_replace_similar_entries(self) -> None:
        # 1. Esame simile -> sostituisce il vecchio
        saved1, rep1 = self.service.add_or_replace_esame("Esame Audiometrico")
        self.assertEqual((saved1, rep1), ("Esame Audiometrico", None))
        saved2, rep2 = self.service.add_or_replace_esame("Audiometria")
        self.assertEqual(saved2, "Audiometria")
        self.assertEqual(rep2, "Esame Audiometrico")
        self.assertIn("Audiometria", self.service.list_esami())
        self.assertNotIn("Esame Audiometrico", self.service.list_esami())

        # 2. Esame completamente diverso -> inserisce nuovo
        saved3, rep3 = self.service.add_or_replace_esame("Spirometria")
        self.assertEqual((saved3, rep3), ("Spirometria", None))

        # 3. Macro-area simile -> sostituisce
        z1, rz1 = self.service.add_or_replace_macro_area("Apparato Cardiovascolare")
        self.assertIsNone(rz1)
        z2, rz2 = self.service.add_or_replace_macro_area("Cardiovascolare")
        self.assertEqual((z2, rz2), ("Cardiovascolare", "Apparato Cardiovascolare"))

        # 4. Distretto simile -> sostituisce
        d1, rd1 = self.service.add_or_replace_distretto("Cardiovascolare", "Cuore e Pericardio")
        self.assertIsNone(rd1)
        d2, rd2 = self.service.add_or_replace_distretto("Cardiovascolare", "Cuore")
        self.assertEqual((d2, rd2), ("Cuore", "Cuore e Pericardio"))

    def test_titolare_analisi_pdf_dir_per_user(self) -> None:
        self.assertEqual(self.service.get_titolare_pdf_dir("Mario Rossi"), "")
        self.service.set_titolare_pdf_dir("Mario Rossi", "D:/Analisi/Mario")
        self.service.set_titolare_pdf_dir("Anna Bianchi", "D:/Analisi/Anna")
        self.assertEqual(self.service.get_titolare_pdf_dir("Mario Rossi"), "D:/Analisi/Mario")
        self.assertEqual(self.service.get_titolare_pdf_dir("Anna Bianchi"), "D:/Analisi/Anna")
        with self.assertRaises(ValueError):
            self.service.set_titolare_pdf_dir("  ", "D:/Analisi/Mario")

    def test_analisi_struttura_crud_and_csv_9col(self) -> None:
        created = self.service.create_analisi(
            AnalisiDTO(
                titolare="Mario Rossi",
                prescrizione="p.pdf",
                esame="Risonanza Magnetica",
                zona="Arti Superiori",
                specifico="Spalla",
                struttura="Centro Diagnostico Rossi",
                data_prescrizione=date(2026, 12, 1),
                data_appuntamento=datetime(2027, 3, 10, 9, 0),
            )
        )
        self.assertEqual(created.struttura, "Centro Diagnostico Rossi")
        loaded = self.service.list_analisi(titolare="Mario Rossi")
        self.assertEqual(loaded[0].struttura, "Centro Diagnostico Rossi")

        csv_9 = self.tmp_dir / "analisi_9.csv"
        csv_9.write_text(
            "titolare,prescrizione,esame,zona,specifico,struttura,data_prescrizione,data_appuntamento,esito\n"
            "Anna Bianchi,p2.pdf,SANGUE,SISTEMICI,SANGUE,Laboratorio Analisi Nord,10/12/2026,15/01/2027 08:30,\n",
            encoding="utf-8",
        )
        stats = import_analisi(csv_9)
        self.assertEqual((stats.processed, stats.inserted, len(stats.errors)), (1, 1, 0))
        anna_rows = self.service.list_analisi(titolare="Anna Bianchi")
        self.assertEqual(anna_rows[0].struttura, "Laboratorio Analisi Nord")


if __name__ == "__main__":
    unittest.main()
