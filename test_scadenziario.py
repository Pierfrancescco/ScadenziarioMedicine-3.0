import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("scadenziario.py")


class ScadenziarioTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.archivio = Path(self.directory.name) / "archivio.json"

    def esegui(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--archivio", str(self.archivio), *args],
            text=True, capture_output=True,
        )

    def test_gestione_voci(self):
        ricetta = self.esegui("aggiungi", "ricetta", "2027-03-01", "Farmaco")
        appuntamento = self.esegui(
            "aggiungi", "appuntamento", "2027-02-01", "Visita", "--ora", "09:30"
        )
        self.assertEqual(ricetta.returncode, 0, ricetta.stderr)
        self.assertEqual(appuntamento.returncode, 0, appuntamento.stderr)
        ricetta_id = ricetta.stdout.strip().split()[-1]
        appuntamento_id = appuntamento.stdout.strip().split()[-1]
        elenco = self.esegui("elenca")
        self.assertEqual(elenco.returncode, 0, elenco.stderr)
        self.assertLess(elenco.stdout.index("Visita"), elenco.stdout.index("Farmaco"))
        self.assertNotIn("Farmaco", self.esegui("elenca", "--tipo", "appuntamento").stdout)
        modifica = self.esegui("modifica", appuntamento_id, "--data", "2027-04-01", "--ora", "10:00")
        self.assertEqual(modifica.returncode, 0, modifica.stderr)
        self.assertIn("2027-04-01 10:00", self.esegui("elenca").stdout)
        self.assertEqual(self.esegui("elimina", ricetta_id).returncode, 0)
        self.assertNotIn("Farmaco", self.esegui("elenca").stdout)
        self.assertEqual(self.archivio.stat().st_mode & 0o777, 0o600)

    def test_input_non_validi_non_modificano_archivio(self):
        self.assertNotEqual(self.esegui("aggiungi", "ricetta", "2027-02-30", "Farmaco").returncode, 0)
        self.assertNotEqual(self.esegui("aggiungi", "appuntamento", "2027-02-01", "Visita").returncode, 0)
        self.assertNotEqual(self.esegui("aggiungi", "ricetta", "2027-02-01", "Farmaco", "--ora", "09:00").returncode, 0)
        self.assertFalse(self.archivio.exists())
        self.assertNotEqual(self.esegui("elimina", "inesistente").returncode, 0)

    def test_archivio_corrotto_non_sovrascritto(self):
        self.archivio.write_text("{", encoding="utf-8")
        risultato = self.esegui("aggiungi", "ricetta", "2027-02-01", "Farmaco")
        self.assertNotEqual(risultato.returncode, 0)
        self.assertEqual(self.archivio.read_text(encoding="utf-8"), "{")

    def test_modifica_non_valida_non_salva(self):
        risultato = self.esegui("aggiungi", "ricetta", "2027-02-01", "Farmaco")
        voce_id = risultato.stdout.strip().split()[-1]
        prima = json.loads(self.archivio.read_text(encoding="utf-8"))
        self.assertNotEqual(self.esegui("modifica", voce_id, "--ora", "09:00").returncode, 0)
        self.assertEqual(json.loads(self.archivio.read_text(encoding="utf-8")), prima)


if __name__ == "__main__":
    unittest.main()
