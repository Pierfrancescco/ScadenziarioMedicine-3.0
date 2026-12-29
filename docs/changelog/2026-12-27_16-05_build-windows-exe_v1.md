# Changelog: Creazione eseguibile Windows `ScadenziarioSalute.exe`

- **Data e ora:** 2026-12-27 16:05
- **Moduli:** `core/config.py`, `core/notifications.py`, `main.py`, `ui/main_window.py`, `ui/inserisci_ricetta_dialog.py`, `ui/nuovo_farmaco_dialog.py`, `ui/elenco_farmaci_dialog.py`, `ui/inserisci_analisi_dialog.py`, `ui/inserisci_visita_dialog.py`, `scripts/build_exe.ps1`, `.gitignore`, `tests/test_error_handling.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Supporto modalità `frozen` (PyInstaller)**:
   - Aggiunti `runtime_base_dir()`, `bundle_dir()` e `AppConfig.resource_path(*parts)` in `core/config.py` per leggere/scrivere i dati (`Sqlite/`, `csv/`, `pdf/`, `backups/`, `logs/`, `.env`, `config.json`) accanto all'eseguibile e caricare `ui/*.ui` e `Immagini/` dal bundle integrato (con eventuale override locale).
   - Aggiornati `core/notifications.py`, `ui/main_window.py` e i 5 dialog in `ui/` per usare `resource_path()` / `runtime_base_dir()`.
2. **Icona e avvio senza terminale (`main.py`)**:
   - Impostato `SetCurrentProcessExplicitAppUserModelID` su Windows e `app.setWindowIcon(Caduceo.ico)` affinché anche la barra delle applicazioni mostri l'icona del Caduceo.
   - Protetto `_setup_logging()` dal caso `sys.stderr is None` tipico degli eseguibili Windows GUI (`--windowed`).
3. **Build PyInstaller (`scripts/build_exe.ps1` + `.gitignore`)**:
   - Installato `pyinstaller 6.22.3` in `.venv`.
   - Creato `scripts/build_exe.ps1` (`--onefile --windowed --icon Immagini\Icone\Caduceo.ico --add-data ui;ui --add-data Immagini;Immagini`).
   - Aggiunti `build/`, `dist/` e `*.spec` a `.gitignore`.

## Verifiche
- Suite unit test: `30/30` superati (incluso il nuovo test `test_resource_path_prefers_local_then_bundle`).
- Verifica PE su `dist\ScadenziarioSalute.exe`: `Subsystem=2` (`IMAGE_SUBSYSTEM_WINDOWS_GUI`, nessuna finestra terminale) e icona `Caduceo.ico` incorporata (`RT_ICON`/`RT_GROUP_ICON`).
