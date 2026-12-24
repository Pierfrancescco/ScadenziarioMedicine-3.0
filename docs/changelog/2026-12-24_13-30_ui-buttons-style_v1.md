# Changelog — Restyling Pulsanti `ui/main.ui` (`v1`)

**Data:** 2026-12-24 13:34  
**Modulo:** `ui-buttons-style`  
**Stato:** Completato

## Obiettivo
Migliorare l'aspetto grafico dei 7 `QPushButton` in `ui/main.ui` con uno stile moderno "Medical Clean", mantenendo il file `.ui` compatibile e modificabile in Qt Designer.

## File coinvolti
- `ui/main.ui` *(modificato)*
- `docs/changelog/2026-12-24_13-30_ui-buttons-style_v1.md` *(creato)*

## Modifiche apportate
1. Centralizzato lo stile QSS su `frameBtn` (`QFrame#frameBtn QPushButton` con stati normale, `:hover`, `:pressed`, `:disabled`), rimuovendo le 7 duplicazioni sui singoli pulsanti.
2. Applicati gradiente tenue bianco/azzurro-ghiaccio, bordo arrotondato (`10px`), `font-weight: 600`, `min-height: 40px` e `margin: 0 24px`.
3. Impostato `cursor` a `PointingHandCursor` su tutti i 7 pulsanti e `spacing: 12` su `verticalLayout`.

## Verifica eseguita
- Caricamento di `ui/main.ui` tramite `PyQt6.uic.loadUi` e verifica della presenza dei 7 `QPushButton` in `frameBtn`.
