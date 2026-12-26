# Changelog — Modifica Ricetta (`btnModificaRecord`) (`v1`)

**Data:** 2026-12-26 13:05  
**Modulo:** `ui-modifica-ricetta`  
**Stato:** Completato

## Obiettivo
Implementare la modifica di una ricetta selezionata in `tableFarmaci` tramite `btnModificaRecord`, riutilizzando `InserisciRicettaDialog` (`ui/inserisci-ricetta.ui`) in modalità modifica.

## File coinvolti
- `core/services.py`, `storage/repository.py` *(aggiunto `update_ricetta`)*
- `ui/inserisci_ricetta_dialog.py` *(modalità modifica con precompilazione campi e salvataggio via `update_ricetta`)*
- `ui/main_window.py` *(collegamento `_on_modifica_record`)*
- `tests/test_farmaci_storage.py` *(aggiunto `test_update_ricetta`)*
- `docs/changelog/2026-12-26_13-05_ui-modifica-ricetta_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`11` test).
- Test headless PyQt6 di `InserisciRicettaDialog` in modalità modifica su ricetta reale da `Sqlite/scadenziario.db`.
