# Changelog — Sistemazione `ui/inserisci-ricetta.ui` (`v1`)

**Data:** 2026-12-26 10:26  
**Modulo:** `ui-inserisci-ricetta`  
**Stato:** Completato

## Obiettivo
Rinominare `ui/inserisici-ricetta.ui` in `ui/inserisci-ricetta.ui`, correggere layout e refusi, sostituire campi data/numerici impropri con `QDateEdit` e `QSpinBox` e uniformare lo stile ai pulsanti di `ui/main.ui`.

## File coinvolti
- `ui/inserisici-ricetta.ui` → `ui/inserisci-ricetta.ui` *(rinominato e ristrutturato)*
- `docs/changelog/2026-12-26_10-24_ui-inserisci-ricetta_v1.md` *(creato)*

## Modifiche apportate
1. Rinominato il file e il widget principale in `dialogInserisciRicetta`.
2. Sostituiti i `QFrame` sovrapposti con `QVBoxLayout` + `QFormLayout` per allineamento automatico di etichette e campi.
3. Sostituiti `lineEditConfezioni` → `spinBoxConfezioni` (`QSpinBox`) e le due `QLineEdit` delle date → `dateEditUltimaRicetta` / `dateEditProssimaRicetta` (`QDateEdit` con `calendarPopup=True`, `dd/MM/yyyy`).
4. Aggiunti `checkBoxRitirato`, `buttonAnnulla`, barra pulsanti orizzontale in basso con stile coerente a `ui/main.ui` e tab-order top-down.

## Verifica eseguita
- Caricamento di `ui/inserisci-ricetta.ui` tramite `PyQt6.uic.loadUi`.
