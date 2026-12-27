# Changelog — Completamento `toolTip` su tutti i file `.ui` (`v1`)

**Data:** 2026-12-27 13:27  
**Modulo:** `ui-tooltips-complete`  
**Stato:** Completato

## Obiettivo
Aggiungere un `toolTip` contestuale in italiano a tutti i 124 widget privi di tooltip negli 8 file `.ui` del progetto (escluso `ui/main-bk.ui`).

## File coinvolti
- `ui/credenziali-smtp.ui`
- `ui/elenco-farmaci.ui`
- `ui/inserisci-analisi.ui`
- `ui/inserisci-ricetta.ui`
- `ui/inserisci-visita.ui`
- `ui/main.ui`
- `ui/nuovo-farmaco.ui`
- `ui/seleziona-prescrizione.ui`
- `docs/changelog/2026-12-27_13-20_ui-tooltips-complete_v1.md` *(creato)*

## Verifica eseguita
- Audit XML: `0` widget senza tooltip su tutti gli 8 file `.ui`.
- Caricamento di tutti gli 8 file `.ui` con `PyQt6.uic.loadUi` (`offscreen`) e suite `unittest` completa (`27` test).
