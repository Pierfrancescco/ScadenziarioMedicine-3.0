# Changelog — Selezione Giorni Preavviso Scadenza (`v1`)

**Data:** 2026-12-26 11:15  
**Modulo:** `notification-days-setting`  
**Stato:** Completato

## Obiettivo
Consentire all'utente di modificare dall'app i giorni di preavviso per le notifiche email tramite una `QComboBox` in `ui/main.ui`, salvando il valore in SQLite e condividendolo con `notify_expirations.py`.

## File coinvolti
- `ui/main.ui` *(aggiunti `lblPreavviso` e `comboPreavvisoGiorni` accanto a `labelIntestazione`)*
- `storage/models.py`, `storage/database.py`, `storage/repository.py` *(tabella `app_settings` / `AppSetting` e metodi `get_notification_days` / `set_notification_days`)*
- `core/services.py` *(esposti `get_notification_days` e `set_notification_days` in `FarmaciService`)*
- `ui/main_window.py` *(caricamento e salvataggio automatico al cambio di `comboPreavvisoGiorni`)*
- `notify_expirations.py` *(lettura valore salvato nel DB quando `--days` non è specificato)*
- `tests/test_notifications.py` *(aggiunto test persistenza impostazione)*
- `docs/changelog/2026-12-26_11-15_notification-days-setting_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`tests/test_farmaci_storage.py` + `tests/test_notifications.py`).
- Test headless `MainWindow` con cambio valore di `comboPreavvisoGiorni` e verifica su DB temporaneo.
