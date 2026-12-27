# Changelog — Notifiche Email Tab Analisi & Gestione Annullamento (`v1`)

**Data:** 2026-12-27 12:42  
**Modulo:** `analisi-email-notifications`  
**Stato:** Completato

## Obiettivo
Estendere le notifiche email automatiche alla Tab Analisi per tutte le 6 fasi (da prenotare, conferma prenotazione, 1 mese prima, 10 giorni prima, 5 giorni prima, giorno stesso alle 08:00) e gestire il caso di analisi/visita annullata.

## File coinvolti
- `core/models.py`, `core/analisi_services.py`, `core/analisi_notifications.py`
- `storage/models.py`, `storage/database.py`, `storage/analisi_repository.py` *(migrazione sicura `annullata` e `notifiche_inviate`)*
- `ui/inserisci-analisi.ui`, `ui/inserisci_analisi_dialog.py`, `ui/main_window.py` *(checkbox `checkBoxAnnullata` e visualizzazione `ANNULLATA`)*
- `notify_expirations.py`, `scripts/register_notification_task.ps1` *(orario predefinito aggiornato a `08:00`)*
- `tests/test_analisi_notifications.py` *(test su tutte e 6 le fasi + annullamento)*
- `docs/changelog/2026-12-27_12-40_analisi-email-notifications_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`24` test) + `notify_expirations.py --dry-run` su `Sqlite/scadenziario.db`.
