# Changelog — Correzione Colonne `scadenziario.csv` e Re-import SQLite (`v1`)

**Data:** 2026-12-26 12:20  
**Modulo:** `fix-scadenziario-columns`  
**Stato:** Completato

## Obiettivo
Allineare `SCADENZIARIO_HEADER`, `import_scadenziario` e la prima riga di `csv/scadenziario.csv` all'ordine reale delle colonne (`tipologia, quantita, confezioni_prescritte`) e ripopolare in sicurezza `Sqlite/scadenziario.db` previo backup.

## File coinvolti
- `storage/import_legacy_csv.py` *(aggiornati `SCADENZIARIO_HEADER` e `import_scadenziario`)*
- `tests/test_farmaci_storage.py` *(aggiornati dati di test)*
- `csv/scadenziario.csv` *(aggiornata riga intestazione previo backup in `backups/`)*
- `Sqlite/scadenziario.db` *(backup in `backups/`, ricreato e ripopolato)*
- `docs/changelog/2026-12-26_12-20_fix-scadenziario-columns_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`tests/test_farmaci_storage.py` + `tests/test_notifications.py`).
- Controllo totali in `Sqlite/scadenziario.db` (`titolari`, `tipologie`, `farmaci`, `ricette`).
