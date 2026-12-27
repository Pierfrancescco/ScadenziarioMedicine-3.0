# Changelog — Pulsanti Separati per Tab con `QStackedWidget` (`v1`)

**Data:** 2026-12-27 12:00  
**Modulo:** `ui-stacked-buttons`  
**Stato:** Completato

## Obiettivo
Sostituire il singolo pannello pulsanti in `ui/main.ui` con un `QStackedWidget` (`stackedBottoni`) a 2 pagine (`pageBtnFarmaci` e `pageBtnAnalisi`), così da poter modificare visivamente in Qt Designer i pulsanti di entrambe le tab.

## File coinvolti
- `ui/main.ui` *(inserito `stackedBottoni` con `pageBtnFarmaci` e `pageBtnAnalisi`)*
- `ui/main_window.py` *(collegati i pulsanti dedicati di `pageBtnAnalisi` e switch automatico su `tabWidget.currentChanged`)*
- `docs/changelog/2026-12-27_12-00_ui-stacked-buttons_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`21` test).
- Test headless PyQt6 su `MainWindow` con verifica cambio pagina automatico di `stackedBottoni` (`0` ↔ `1`).
