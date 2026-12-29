# Changelog: Avvio rapido `.exe` con build PyInstaller `--onedir`

- **Data e ora:** 2026-12-29 22:30
- **Moduli:** `scripts/build_exe.ps1`, `.gitignore`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **`scripts/build_exe.ps1`**:
   - Passata la compilazione PyInstaller da `--onefile` a `--onedir` (mantenendo `--windowed`, `--clean`, icona `Immagini\Icone\Caduceo.ico` e risorse `ui`/`Immagini`), eliminando la decompressione di 41 MB in `%TEMP%` ad ogni avvio.
   - Aggiornata la verifica finale su `dist\ScadenziarioSalute\ScadenziarioSalute.exe`.
2. **`.gitignore`**:
   - Aggiunti `_internal/` e `ScadenziarioSalute.exe` per consentire di copiare l'eseguibile e le librerie nella cartella del progetto senza tracciarli in Git.

## Verifiche
- Compilazione completa tramite `.\scripts\build_exe.ps1`.
- Verifica PE `Subsystem=2` (nessuna finestra terminale) e icona `Caduceo.ico` incorporata.
- Misura comparativa del tempo reale di avvio rispetto ai `17,41s` della versione `--onefile`.
