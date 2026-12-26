"""Test unitari per configurazione, servizi core, modelli Peewee e importer CSV Farmaci."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from core.config import load_config
from core.models import RicettaDTO
from core.services import FarmaciService, parse_bool_flexible, parse_date_flexible
from storage.database import backup_database, db, init_database
from storage.import_legacy_csv import (
    SCADENZIARIO_HEADER,
    ensure_scadenziario_header,
    import_elenco_farmaci,
    import_scadenziario,
)
from storage.repository import PeeweeFarmaciRepository


class FarmaciStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.db_path = self.tmp_dir / "Sqlite" / "test.db"
        init_database(self.db_path)
        self.repo = PeeweeFarmaciRepository()
        self.service = FarmaciService(self.repo)

    def tearDown(self) -> None:
        if not db.is_closed():
            db.close()
        self._tmp.cleanup()

    def test_load_config_resolves_paths(self) -> None:
        cfg = load_config(base_dir=Path.cwd())
        self.assertEqual(cfg.db_path.name, "scadenziario.db")
        self.assertEqual(cfg.db_path.parent.name, "Sqlite")

    def test_service_crud_and_filter(self) -> None:
        self.service.save_farmaco("Tachipirina", "1000", "Compresse", "16")
        self.service.create_ricetta(
            RicettaDTO(
                titolare="Mario Rossi",
                farmaco="Tachipirina",
                mg="1000",
                quantita="16",
                confezioni_prescritte=2,
                tipologia="Compresse",
                ultima_ricetta=date(2026, 12, 1),
                prossima_ricetta=date(2026, 12, 30),
                ritirato=False,
                ricetta="ricetta_01.pdf",
            )
        )
        self.service.create_ricetta(
            RicettaDTO(
                titolare="Anna Bianchi",
                farmaco="Cardioaspirin",
                mg="100",
                quantita="30",
                confezioni_prescritte=1,
                tipologia="Compresse",
                ultima_ricetta=date(2026, 12, 10),
                prossima_ricetta=date(2027, 1, 9),
                ritirato=True,
                ricetta="",
            )
        )

        all_rows = self.service.list_ricette()
        self.assertEqual(len(all_rows), 2)
        mario_rows = self.service.list_ricette(titolare="Mario Rossi")
        self.assertEqual(len(mario_rows), 1)
        self.assertFalse(mario_rows[0].ritirato)

        self.assertTrue(self.service.mark_ritirato(mario_rows[0].id, True))  # type: ignore[arg-type]
        self.assertTrue(self.service.list_ricette(titolare="Mario Rossi")[0].ritirato)

    def test_ensure_scadenziario_header_idempotent_and_backup(self) -> None:
        csv_file = self.tmp_dir / "scadenziario.csv"
        backup_dir = self.tmp_dir / "backups"
        csv_file.write_text(
            "Mario Rossi;Tachipirina;1000;16;2;Compresse;01/12/2026;31/12/2026;No;r1.pdf\r\n",
            encoding="utf-8",
        )

        added = ensure_scadenziario_header(csv_file, backup_dir=backup_dir)
        self.assertTrue(added)
        lines = csv_file.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], ";".join(SCADENZIARIO_HEADER))
        self.assertEqual(len(list(backup_dir.glob("*.bak"))), 1)

        # Seconda chiamata: idempotente, non duplica header
        added_again = ensure_scadenziario_header(csv_file, backup_dir=backup_dir)
        self.assertFalse(added_again)

    def test_import_csv_idempotent_and_edge_cases(self) -> None:
        elenco = self.tmp_dir / "elenco-farmaci.csv"
        elenco.write_text(
            "nome,mg,tipologia,quantita\n"
            "Tachipirina,1000,Compresse,16\n"
            ",500,Compresse,10\n",
            encoding="utf-8",
        )
        s1 = import_elenco_farmaci(elenco)
        self.assertEqual((s1.processed, s1.inserted, s1.skipped), (2, 1, 1))
        s2 = import_elenco_farmaci(elenco)
        self.assertEqual(s2.inserted, 0)

        scad = self.tmp_dir / "scadenziario.csv"
        scad.write_text(
            ",".join(SCADENZIARIO_HEADER) + "\n"
            "Mario Rossi,Tachipirina,1000,16,2,Compresse,01/12/2026,31/12/2026,si,r1.pdf\n"
            "Anna Bianchi,Aspirina,100,30,1,Compresse,data-errata,31/12/2026,no,\n",
            encoding="utf-8",
        )
        r1 = import_scadenziario(scad)
        self.assertEqual((r1.processed, r1.inserted, r1.skipped), (2, 1, 1))
        self.assertEqual(len(r1.errors), 1)
        r2 = import_scadenziario(scad)
        self.assertEqual(r2.inserted, 0)

    def test_parsers_and_db_backup(self) -> None:
        self.assertEqual(parse_date_flexible("26/12/2026"), date(2026, 12, 26))
        self.assertEqual(parse_date_flexible("2026-12-26"), date(2026, 12, 26))
        self.assertIsNone(parse_date_flexible("   "))
        self.assertTrue(parse_bool_flexible("Sì"))
        self.assertFalse(parse_bool_flexible("No"))

        bk = backup_database(self.db_path, self.tmp_dir / "backups")
        self.assertIsNotNone(bk)
        self.assertTrue(bk.is_file())  # type: ignore[union-attr]


if __name__ == "__main__":
    unittest.main()
