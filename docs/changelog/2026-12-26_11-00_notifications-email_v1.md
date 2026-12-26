# Changelog — Notifiche Email Scadenze & Task Scheduler (`v1`)

**Data:** 2026-12-26 11:05  
**Modulo:** `notifications-email`  
**Stato:** Completato

## Obiettivo
Implementare il controllo automatico delle ricette in scadenza entro 7 giorni, l'invio email via Gmail SMTP senza duplicati e la registrazione in Windows Task Scheduler per l'esecuzione giornaliera anche ad app chiusa.

## File coinvolti
- `.env.example` *(creato)*
- `core/models.py`, `core/notifications.py` *(aggiornato / creato)*
- `storage/models.py`, `storage/database.py`, `storage/repository.py` *(aggiornati con `ultima_notifica_inviata` e migrazione sicura)*
- `notify_expirations.py` *(creato)*
- `scripts/register_notification_task.ps1` *(creato)*
- `tests/test_notifications.py` *(creato)*
- `docs/changelog/2026-12-26_11-00_notifications-email_v1.md` *(creato)*

## Verifica eseguita
- Test automatici `unittest` (`tests/test_farmaci_storage.py` + `tests/test_notifications.py`).
- Esecuzione `notify_expirations.py --dry-run` su `Sqlite/scadenziario.db` per verificare la migrazione e la selezione senza invio reale.
