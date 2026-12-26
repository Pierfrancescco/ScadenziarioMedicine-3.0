# Changelog — Dialoghi `Nuovo Farmaco` & `Elenco Farmaci` (`v1`)

**Data:** 2026-12-26 13:00  
**Modulo:** `ui-farmaci-dialogs`  
**Stato:** Completato

## Obiettivo
Modernizzare `ui/nuovo-farmaco.ui` e `ui/elenco-farmaci.ui` nello stile di `main.ui`/`inserisci-ricetta.ui`, aggiungere `update_farmaco` e `delete_farmaco` in `core/`/`storage/`, e collegare i pulsanti **Nuovo Farmaco** e **Modifica Farmaco** in `InserisciRicettaDialog`.

## File coinvolti
- `ui/nuovo-farmaco.ui`, `ui/elenco-farmaci.ui` *(ristrutturati con layout responsivi e stile Medical Clean)*
- `core/services.py`, `storage/repository.py` *(aggiunti `update_farmaco` e `delete_farmaco`)*
- `ui/nuovo_farmaco_dialog.py`, `ui/elenco_farmaci_dialog.py`, `ui/__init__.py` *(creati / aggiornati)*
- `ui/inserisci_ricetta_dialog.py` *(collegati i pulsanti e refresh automatico delle combo)*
- `tests/test_farmaci_storage.py` *(aggiunto `test_update_and_delete_farmaco`)*
- `docs/changelog/2026-12-26_13-00_ui-farmaci-dialogs_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`tests/test_farmaci_storage.py` + `tests/test_notifications.py`).
- Test headless PyQt6 di `InserisciRicettaDialog`, `NuovoFarmacoDialog` ed `ElencoFarmaciDialog` su `Sqlite/scadenziario.db`.
