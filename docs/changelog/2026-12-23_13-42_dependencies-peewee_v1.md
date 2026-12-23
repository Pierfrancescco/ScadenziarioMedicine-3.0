# Changelog — Installazione `peewee` (`v1`)

**Data:** 2026-12-23 13:43  
**Modulo:** `dependencies-peewee`  
**Stato:** Completato

## Obiettivo
Installare `peewee` nell'ambiente virtuale `.venv` per la modellazione e gestione del database SQLite in `storage/` e aggiornare `requirements.txt`.

## File coinvolti
- `requirements.txt` *(aggiornato)*
- `docs/changelog/2026-12-23_13-42_dependencies-peewee_v1.md` *(creato)*

## Modifiche apportate
1. Installato `peewee==4.5.4` nella `.venv`.
2. Aggiornato `requirements.txt` includendo `peewee==4.5.4` e `PyQt6==6.12.2`.

## Verifica eseguita
- `.\.venv\Scripts\python.exe -c "import peewee; print('peewee:', peewee.__version__)"` → `peewee: 4.5.4`
- `.\.venv\Scripts\pip.exe list` → confermato `peewee 4.5.4`.
