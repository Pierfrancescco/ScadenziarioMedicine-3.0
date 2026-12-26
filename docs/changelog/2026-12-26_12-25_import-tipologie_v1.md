# Changelog — Importazione `Tipologie.csv` (`v1`)

**Data:** 2026-12-26 12:25  
**Modulo:** `import-tipologie`  
**Stato:** Completato

## Obiettivo
Aggiungere l'importer idempotente `import_tipologie` in `storage/import_legacy_csv.py` e popolare la tabella `tipologie` di `Sqlite/scadenziario.db` con tutte le voci di `csv/Tipologie.csv`.

## File coinvolti
- `storage/import_legacy_csv.py`, `storage/__init__.py` *(aggiunto ed esportato `import_tipologie`)*
- `tests/test_farmaci_storage.py` *(aggiunto `test_import_tipologie_idempotent`)*
- `Sqlite/scadenziario.db` *(aggiornato previo backup in `backups/`)*
- `docs/changelog/2026-12-26_12-25_import-tipologie_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`tests/test_farmaci_storage.py` + `tests/test_notifications.py`).
- Importazione reale su `Sqlite/scadenziario.db` (previo backup) e verifica totale righe in `tipologie`.
