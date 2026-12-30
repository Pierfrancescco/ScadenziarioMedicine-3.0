# Changelog: Separazione campi `Medico` e `Struttura` nelle Visite

- **Data e ora:** 2026-12-30 20:20
- **Moduli:** `core/models.py`, `core/visite_notifications.py`, `storage/models.py`, `storage/database.py`, `storage/visite_repository.py`, `storage/import_legacy_csv.py`, `ui/main.ui`, `ui/main_window.py`, `ui/inserisci-visita.ui`, `ui/inserisci_visita_dialog.py`, `tests/test_visite.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Dominio & Notifiche (`core/`)**:
   - Sostituito `medico_struttura` in `VisitaDTO` con i due campi atomici `medico` e `struttura`.
   - Aggiornata la composizione email in `core/visite_notifications.py` (`con <medico> presso <struttura>`).
2. **Database & Import (`storage/`)**:
   - Aggiornato `Visita` in `storage/models.py` e `PeeweeVisiteRepository` in `storage/visite_repository.py`.
   - Aggiunta migrazione automatica sicura in `_ensure_schema_migrations()` (`storage/database.py`) che crea `medico` e `struttura` e migra eventuali valori esistenti da `medico_struttura` (splittando su `" - "` se presente).
   - Aggiornato `VISITE_HEADER` e `import_visite()` in `storage/import_legacy_csv.py` con retrocompatibilità per i vecchi CSV a 9 colonne.
3. **Interfaccia (`ui/`)**:
   - Divisa la colonna `Medico / Struttura` di `tableVisite` in `ui/main.ui` nelle due colonne **`Medico`** e **`Struttura`** (e aggiornato `refresh_visite()` in `ui/main_window.py`).
   - Aggiunto il campo `lineEditStruttura` subito sotto `lineEditMedico` in `ui/inserisci-visita.ui` (completo di `toolTip` e `<tabstops>`) e collegato in `ui/inserisci_visita_dialog.py`.

## Verifiche
- Aggiornati i test in `tests/test_visite.py` (CRUD, notifiche, import 10 colonne e retrocompatibilità 9 colonne).
- Audit XML `toolTip` e `<tabstops>` su tutti i 7 `.ui` + suite completa `unittest` (`34/34`).
