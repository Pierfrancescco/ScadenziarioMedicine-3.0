# Changelog: Aggiunta campo `Struttura` nella sezione Analisi

- **Data e ora:** 2026-12-31 15:20
- **Moduli:** `core/models.py`, `core/analisi_notifications.py`, `storage/models.py`, `storage/database.py`, `storage/analisi_repository.py`, `storage/import_legacy_csv.py`, `csv/Analisi.csv`, `ui/main.ui`, `ui/main_window.py`, `ui/inserisci-analisi.ui`, `ui/inserisci_analisi_dialog.py`, `tests/test_analisi_storage.py`, `tests/test_analisi_notifications.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Dominio & Notifiche (`core/`)**:
   - Aggiunto `struttura: str = ""` a `AnalisiDTO`.
   - Inclusa `" presso <Struttura>"` nei testi email di conferma, promemoria e annullamento in `core/analisi_notifications.py`.
2. **Database & CSV (`storage/`, `csv/Analisi.csv`)**:
   - Aggiunta colonna `struttura` al modello `Analisi` con migrazione automatica sicura in `_ensure_schema_migrations()` (previo backup WAL-safe del DB reale).
   - Aggiornati `PeeweeAnalisiRepository`, `ANALISI_HEADER` e `import_analisi()` (retrocompatibile con CSV a 8 colonne) e aggiornato `csv/Analisi.csv` a 9 colonne.
3. **Interfaccia (`ui/`)**:
   - Aggiunta colonna **`Struttura`** in `tableAnalisi` (`ui/main.ui` + `ui/main_window.py`, 9 colonne totali).
   - Aggiunta riga **`Struttura`** (`lineEditStruttura`, completa di `toolTip` e `<tabstops>`) in `ui/inserisci-analisi.ui` e collegata in `ui/inserisci_analisi_dialog.py`.
4. **Build & deploy**:
   - Ricompilato `--onedir`, copiati `ScadenziarioSalute.exe` + `_internal/` nella root e pushato su `main`.
