# Changelog — Lunghezza Minima Password SMTP (`v1`)

**Data:** 2026-12-26 16:12  
**Modulo:** `smtp-password-min-length`  
**Stato:** Completato

## Obiettivo
Imporre una lunghezza minima di 8 caratteri alla password SMTP in `save_smtp_credentials` e aggiornare il testo suggerimento in `ui/credenziali-smtp.ui`.

## File coinvolti
- `core/notifications.py` (`MIN_SMTP_PASSWORD_LENGTH = 8`)
- `ui/credenziali-smtp.ui` (`placeholderText` aggiornato)
- `tests/test_error_handling.py` (verifica rifiuto password < 8 caratteri)
- `docs/changelog/2026-12-26_16-12_smtp-password-min-length_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`18` test).
