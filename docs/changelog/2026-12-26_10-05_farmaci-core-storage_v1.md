# Changelog — Tab Farmaci: `core/`, `storage/` (Peewee) e `csv/scadenziario.csv` (`v1`)

**Data:** 2026-12-26 10:10  
**Modulo:** `farmaci-core-storage`  
**Stato:** Completato

## Obiettivo
Implementare la configurazione esterna, i servizi di dominio puri in `core/`, la persistenza SQLite con `peewee` in `storage/`, l'aggiunta dell'intestazione a `csv/scadenziario.csv` e l'importer CSV idempotente per la tab Farmaci.

## File coinvolti
- `config.example.json` *(creato)*
- `core/__init__.py`, `core/config.py`, `core/models.py`, `core/services.py` *(creati)*
- `storage/__init__.py`, `storage/database.py`, `storage/models.py`, `storage/repository.py`, `storage/import_legacy_csv.py` *(creati)*
- `tests/test_farmaci_storage.py` *(creato)*
- `csv/scadenziario.csv` *(aggiunta riga intestazione in testa, con backup preventivo in `backups/`)*
- `Sqlite/scadenziario.db` *(inizializzato con tabelle `titolari`, `tipologie`, `farmaci`, `ricette`)*
- `docs/changelog/2026-12-26_10-05_farmaci-core-storage_v1.md` *(creato)*

## Verifica eseguita
- Test automatici `unittest` (`tests/test_farmaci_storage.py`).
- Verifica aggiunta intestazione su `csv/scadenziario.csv` e inizializzazione tabelle su `Sqlite/scadenziario.db`.
