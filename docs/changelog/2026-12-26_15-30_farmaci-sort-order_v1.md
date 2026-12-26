# Changelog — Ordinamento Tabella Farmaci (`v1`)

**Data:** 2026-12-26 15:30  
**Modulo:** `farmaci-sort-order`  
**Stato:** Completato

## Obiettivo
Ordinare `FarmaciService.list_ricette` in modo deterministico affinché in cima alla tabella compaiano sempre le prossime medicine da ordinare/ritirare.

## File coinvolti
- `core/services.py` *(aggiornato `FarmaciService.list_ricette`)*
- `tests/test_farmaci_storage.py` *(aggiunto `test_list_ricette_orders_due_first`)*
- `docs/changelog/2026-12-26_15-30_farmaci-sort-order_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`16` test).
