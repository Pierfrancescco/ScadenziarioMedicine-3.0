# Changelog: Opzione Mostra password nel dialogo Credenziali SMTP

- **Data e ora:** 2026-12-27 15:10
- **Modulo:** `ui/credenziali-smtp.ui`, `ui/main_window.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **`ui/credenziali-smtp.ui`**:
   - Aggiunta la checkbox `checkMostraPassword` ("Mostra password") sotto il campo `editPassword`, completa di `toolTip`, cursore `PointingHandCursor`, stile QSS coerente e ordine `<tabstops>`.
   - Portata l'altezza della finestra da `240` a `270` px.
2. **`ui/main_window.py`**:
   - Collegato il segnale `checkMostraPassword.toggled` di `SmtpCredentialsDialog` al metodo `_on_toggle_password` per alternare `editPassword` tra `QLineEdit.EchoMode.Normal` e `QLineEdit.EchoMode.Password`.

## Verifiche
- Test offscreen su `SmtpCredentialsDialog`: stato iniziale mascherato (`Password`), visibile in chiaro (`Normal`) con checkbox selezionata, di nuovo mascherato alla deselezione.
- Verifica XML che tutti i widget in `ui/credenziali-smtp.ui` abbiano un `toolTip`.
- Esecuzione completa della suite di test `unittest`.
