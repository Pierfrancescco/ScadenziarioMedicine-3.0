# Changelog: Pulizia schema `visite`, aggiornamento `csv/visite.csv` e rebuild `.exe`

- **Data e ora:** 2026-12-30 20:42
- **Moduli:** `storage/database.py`, `csv/visite.csv`, `Sqlite/scadenziario.db`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **`storage/database.py`**:
   - Aggiunto `ALTER TABLE visite DROP COLUMN medico_struttura;` al termine della migrazione automatica in `_ensure_schema_migrations()`.
2. **`Sqlite/scadenziario.db` (previo backup WAL-safe in `backups/`)**:
   - Corretta riga `id=1` (`medico = "Gambero Federica"`, `struttura = "Via del vespro"`) ed eliminata la colonna legacy `medico_struttura`.
3. **`csv/visite.csv`**:
   - Aggiornato al formato a 10 colonne (`titolare,specialita,medico,struttura,...`) allineato ai record del database.
4. **Build & deploy locale**:
   - Ricompilato `dist/ScadenziarioSalute/ScadenziarioSalute.exe` (`--onedir`) e copiati `ScadenziarioSalute.exe` + `_internal/` nella root.
