# Changelog — `farmaci-ignore.csv`, `Mostra Storico` e `Sospendi / Riattiva` (`v1`)

**Data:** 2026-12-26 16:02  
**Modulo:** `ignore-and-history`  
**Stato:** Completato

## Obiettivo
Consentire la sospensione dei farmaci dismessi tramite `csv/farmaci-ignore.csv` (senza modificare il `.db`), mostrare in vista normale l'ultima ricetta di ciascuna medicina attiva, aggiungere il pulsante `Mostra Storico` in `ui/main.ui` e `Sospendi / Riattiva` in `ui/elenco-farmaci.ui`.

## File coinvolti
- `csv/farmaci-ignore.csv` *(creato con sola intestazione `nome`)*
- `core/ignore_list.py` *(creato)*
- `core/services.py`, `core/notifications.py`, `notify_expirations.py` *(filtraggio `ignored_names` e `latest_only`)*
- `ui/main.ui`, `ui/main_window.py` *(aggiunto e collegato `btnMostraStorico`)*
- `ui/elenco-farmaci.ui`, `ui/elenco_farmaci_dialog.py` *(aggiunta colonna `Stato` e pulsante `buttonToggleIgnore`)*
- `ui/inserisci_ricetta_dialog.py` *(esclusione farmaci sospesi dalla combo in inserimento)*
- `tests/test_ignore_and_history.py` *(creato)*
- `docs/changelog/2026-12-26_16-00_ignore-and-history_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`19` test).
- Test headless PyQt6 su `MainWindow` (`btnMostraStorico` off/on) ed `ElencoFarmaciDialog` (`5` colonne).
