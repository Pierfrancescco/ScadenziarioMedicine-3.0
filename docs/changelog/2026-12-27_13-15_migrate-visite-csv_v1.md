# Changelog — Migrazione Visite da `Analisi.csv` a `visite.csv` e Riallineamento DB (`v1`)

**Data:** 2026-12-27 13:15  
**Modulo:** `migrate-visite-csv`  
**Stato:** Completato

## Obiettivo
Separare le 2 righe di tipo `VISITA` (Diabetologia e Cardiologia) da `csv/Analisi.csv` creando `csv/visite.csv`, aggiungere `import_visite` in `storage/import_legacy_csv.py` e riallineare le tabelle `analisi` e `visite` in `Sqlite/scadenziario.db` previo backup.

## File coinvolti
- `backups/` *(backup preventivo di `csv/Analisi.csv` e `Sqlite/scadenziario.db`)*
- `csv/Analisi.csv` *(rimosse le 2 righe `VISITA`; restano 15 analisi)*
- `csv/visite.csv` *(creato con 2 visite: Diabetologia e Cardiologia)*
- `storage/import_legacy_csv.py`, `storage/__init__.py` *(aggiunto `VISITE_HEADER` e `import_visite`)*
- `Sqlite/scadenziario.db` *(riallineate tabelle `analisi` → 15 e `visite` → 2)*
- `tests/test_visite.py` *(aggiunto `test_import_visite_idempotent`)*
- `docs/changelog/2026-12-27_13-15_migrate-visite-csv_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`27` test) + verifica conteggi `analisi=15`, `visite=2`, `0` errori di importazione.
