# Changelog: Fix finali QA, deduplicazione controller cartelle e ricompilazione `.exe`

- **Data e ora:** 2026-12-29 20:45
- **Moduli:** `ui/ui_loader.py`, `ui/inserisci_ricetta_dialog.py`, `ui/inserisci_analisi_dialog.py`, `ui/inserisci_visita_dialog.py`, `ui/main_window.py`, `ui/inserisci-visita.ui`, `ui/elenco-farmaci.ui`, `main.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Deduplicazione (`ui/ui_loader.py` + 3 dialog)**:
   - Estratto `TitolareFolderController` in `ui/ui_loader.py` (con protezione da popup indesiderati al clic su `Annulla`) e rimosse ~180 righe duplicate da `inserisci_ricetta_dialog.py`, `inserisci_analisi_dialog.py` e `inserisci_visita_dialog.py`.
2. **Logging esplicito (`main.py`)**:
   - Sostituito `except Exception: pass` in `_set_windows_app_id()` con `logging.debug(...)`.
3. **Robustezza QSS (`ui/main_window.py`)**:
   - Racchiusi tra virgolette i percorsi `image: url("...")` in `_load_images()`.
4. **Accessibilità da tastiera (`ui/inserisci-visita.ui`, `ui/elenco-farmaci.ui`)**:
   - Aggiunta la sezione `<tabstops>` completa.
5. **Ricompilazione `.exe`**:
   - Rigenerato `dist/ScadenziarioSalute.exe` aggiornato con tutte le nuove funzionalità.

## Verifiche
- Audit statico & UI: `0` `except: pass`, `0` bare `except`, `0` tooltip mancanti, `0` `<tabstops>` mancanti sui dialog.
- Suite unit test: `33/33` superati.
- Verifica PE su `dist/ScadenziarioSalute.exe`: `Subsystem=2` (GUI/NoConsole) e icona `Caduceo.ico` incorporata.
