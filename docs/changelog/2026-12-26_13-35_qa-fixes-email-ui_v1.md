# Changelog — Fix QA, Logging, Allegati PDF e UI Email Notifiche (`v1`)

**Data:** 2026-12-26 13:35  
**Modulo:** `qa-fixes-email-ui`  
**Stato:** Completato

## Obiettivo
Applicare tutti i fix emersi dalla revisione Senior QA (gestione errori robusta, logging su file, portabilità percorsi, rimozione email hardcoded, archiviazione/deduplica PDF, `dateEditProssimaRicetta` editabile) e aggiungere in `ui/main.ui` la `QLineEdit` destinatario + pulsante credenziali SMTP.

## File coinvolti
- `.gitignore` *(aggiunto `logs/`)*
- `core/config.py`, `core/notifications.py`, `core/services.py`, `core/attachments.py`
- `storage/repository.py`
- `ui/ui_loader.py`, `ui/main.ui`, `ui/inserisci-ricetta.ui`, `ui/main_window.py`, `ui/inserisci_ricetta_dialog.py`, `ui/nuovo_farmaco_dialog.py`, `ui/elenco_farmaci_dialog.py`
- `main.py`, `notify_expirations.py`
- `tests/test_error_handling.py`
- `docs/changelog/2026-12-26_13-35_qa-fixes-email-ui_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`15` test).
- Test headless `MainWindow` su `lineEditEmailNotifiche` e `btnConfiguraEmail` + `notify_expirations.py --dry-run`.
