# Changelog — Pulsanti `+` con Controllo Similitudine e Sostituzione (`v1`)

**Data:** 2026-12-27 12:30  
**Modulo:** `ui-analisi-add-buttons`  
**Stato:** Completato

## Obiettivo
Aggiungere i 3 pulsanti `+` accanto alle combo `Esame`, `Zona / Apparato` e `Distretto Specifico` in `ui/inserisci-analisi.ui` con rilevamento automatico di voci esistenti equivalenti/simili, sostituzione automatica (mantenendo i collegamenti FK in SQLite) e conferma esplicita all'utente.

## File coinvolti
- `core/analisi_services.py` (`find_similar_entry`, `add_or_replace_esame`, `add_or_replace_macro_area`, `add_or_replace_distretto`)
- `storage/analisi_repository.py` (`add_esame`, `rename_esame`, `add_zona`, `rename_macro_area`, `rename_distretto`)
- `ui/inserisci-analisi.ui` (`buttonAddEsame`, `buttonAddZona`, `buttonAddSpecifico`)
- `ui/inserisci_analisi_dialog.py` (collegamento pulsanti `+` + `QMessageBox` sostituzione/inserimento)
- `tests/test_analisi_storage.py` (`test_add_or_replace_similar_entries`)
- `docs/changelog/2026-12-27_12-20_ui-analisi-add-buttons_v1.md` *(creato)*

## Verifica eseguita
- Suite `unittest` completa (`22` test) + test headless PyQt6 su `InserisciAnalisiDialog`.
