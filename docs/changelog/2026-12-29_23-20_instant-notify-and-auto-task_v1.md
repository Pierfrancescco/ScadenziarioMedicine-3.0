# Changelog: Invio immediato email al salvataggio & Auto-attivazione Task Windows

- **Data e ora:** 2026-12-29 23:20
- **Moduli:** `core/notifications.py`, `core/task_scheduler.py`, `core/services.py`, `core/analisi_services.py`, `core/visite_services.py`, `notify_expirations.py`, `main.py`, `ui/main_window.py`, `tests/test_error_handling.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **`core/notifications.py` & `notify_expirations.py`**:
   - Spostato `GmailSmtpSender` (con `timeout=30`) in `core/notifications.py` ed esposta `run_notifications()` in `notify_expirations.py`.
2. **`core/task_scheduler.py` & `main.py`**:
   - Creato il modulo `core/task_scheduler.py` per verificare (`schtasks /Query`) e registrare automaticamente il task Windows `ScadenziarioSaluteNotifiche` alle `08:00` con `StartWhenAvailable` senza finestre console (`CREATE_NO_WINDOW`).
   - Aggiunto il flag headless `--notify-only` in `main.py` affinché il task pianificato funzioni anche sull'eseguibile `.exe` distribuito su PC senza Python.
3. **`ui/main_window.py`**:
   - Avviata all'apertura di `MainWindow` la verifica/registrazione automatica del task in un thread daemon (zero impatto sui tempi di avvio).
   - Aggiunto `_trigger_background_notifications(section)` protetto da `threading.Lock` al salvataggio/aggiornamento di Farmaci, Analisi e Visite: l'email parte subito in background, marca i tag anti-duplicato nel DB e tollera silenziosamente la modalità offline.

## Verifiche
- Suite unit test: `34/34` superati (incluso `test_task_scheduler_command_for_python_and_frozen`).
- Verifica `notify_expirations.py --dry-run` e ricompilazione `--onedir` di `dist/ScadenziarioSalute/ScadenziarioSalute.exe`.
