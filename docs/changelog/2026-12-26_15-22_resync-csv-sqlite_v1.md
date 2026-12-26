# Changelog — Backup CSV e Riallineamento `Sqlite/scadenziario.db` (`v1`)

**Data:** 2026-12-26 15:23  
**Modulo:** `resync-csv-sqlite`  
**Stato:** Completato

## Obiettivo
Mettere in sicurezza i nuovi CSV copiati dall'utente con un backup completo in `backups/`, aggiungere l'intestazione a `csv/scadenziario.csv` e riallineare `Sqlite/scadenziario.db` preservando `app_settings`.

## File coinvolti
- `backups/csv_<timestamp>/` *(backup completo di tutti i CSV)*
- `backups/scadenziario_<timestamp>.db` *(backup DB precedente)*
- `csv/scadenziario.csv` *(aggiunta riga intestazione)*
- `Sqlite/scadenziario.db` *(riallineato con `Tipologie.csv`, `ElencoFarmaci.csv`, `scadenziario.csv`)*
- `docs/changelog/2026-12-26_15-22_resync-csv-sqlite_v1.md` *(creato)*

## Verifica eseguita
- Controllo totali importazione (`processed`, `inserted`, `skipped`, `errors`) e `notify_expirations.py --dry-run`.
