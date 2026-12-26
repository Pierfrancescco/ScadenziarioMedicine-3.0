# Changelog — Creazione `ui/credenziali-smtp.ui` (`v1`)

**Data:** 2026-12-26 16:07  
**Modulo:** `ui-credenziali-smtp`  
**Stato:** Completato

## Obiettivo
Creare `ui/credenziali-smtp.ui` editabile in Qt Designer e collegarlo a `SmtpCredentialsDialog` in `ui/main_window.py`.

## File coinvolti
- `ui/credenziali-smtp.ui` *(creato)*
- `ui/main_window.py` *(aggiornato `SmtpCredentialsDialog` per caricare il `.ui` via `load_ui_safe`)*
- `docs/changelog/2026-12-26_16-06_ui-credenziali-smtp_v1.md` *(creato)*

## Verifica eseguita
- Test headless `SmtpCredentialsDialog` + suite `unittest` completa (`18` test).
