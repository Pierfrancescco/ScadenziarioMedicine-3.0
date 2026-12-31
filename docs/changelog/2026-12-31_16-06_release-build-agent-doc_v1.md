# Changelog: Ottimizzazione `Agents/Release & Build Agent.md`

- **Data e ora:** 2026-12-31 16:06
- **Modulo:** `Agents/Release & Build Agent.md`
- **Versione operazione:** `v1`

## Modifiche effettuate
- Personalizzato `Agents/Release & Build Agent.md` sull'architettura reale di **Scadenziario Salute** (`core/version.py`, `scripts/build_exe.ps1` `--onedir`, verifica PE `Subsystem=2` + `Caduceo.ico`, copia automatica di `ScadenziarioSalute.exe` + `_internal/` nella root, suite `unittest`, `CHANGELOG.md` + `docs/changelog/`).
- Aggiunto l'obbligo esplicito di sincronizzare il numero di versione nel **`windowTitle` di `MainWindow`** (`ui/main.ui` e `ui/main_window.py`) ad ogni rilascio.
