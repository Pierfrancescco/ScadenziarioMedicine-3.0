# Changelog: Cartella PDF dedicata per Titolare in Analisi e Visite

- **Data e ora:** 2026-12-29 20:35
- **Moduli:** `storage/models.py`, `storage/database.py`, `storage/analisi_repository.py`, `storage/visite_repository.py`, `core/analisi_services.py`, `core/visite_services.py`, `ui/inserisci-analisi.ui`, `ui/inserisci-visita.ui`, `ui/inserisci_analisi_dialog.py`, `ui/inserisci_visita_dialog.py`, `tests/test_analisi_storage.py`, `tests/test_visite.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Database & Migrazione (`storage/`)**:
   - Aggiunte le colonne `cartella_analisi_pdf` e `cartella_visite_pdf` su `Titolare` (`storage/models.py`) con migrazione automatica sicura in `_ensure_schema_migrations()` (`storage/database.py`).
2. **Repository & Servizi (`storage/`, `core/`)**:
   - Implementati `get_titolare_pdf_dir()` e `set_titolare_pdf_dir()` su `PeeweeAnalisiRepository` / `AnalisiService` e `PeeweeVisiteRepository` / `VisiteService`.
3. **Interfaccia (`ui/`)**:
   - Aggiunta la riga **Cartella Analisi** in `ui/inserisci-analisi.ui` e **Cartella Visite** in `ui/inserisci-visita.ui` (subito sotto **Titolare**, con `lineEditCartellaTitolare`, `buttonCartellaTitolare` `"Scegli cartella..."` e `toolTip` in italiano).
   - Aggiornati `InserisciAnalisiDialog` e `InserisciVisitaDialog` per sincronizzare la cartella al cambio titolare, salvarla nel DB e usarla in `Sfoglia PDF...` sia per Prescrizione sia per Esito/Referto (con fallback automatico su `pdf/prescrizioni` o `pdf/esiti`).

## Verifiche
- Test unitari dedicati su `AnalisiService` e `VisiteService` + test offscreen su `InserisciAnalisiDialog` e `InserisciVisitaDialog`.
- Audit XML `toolTip` (`0` mancanti su tutti i 7 `.ui`) e suite completa `unittest`.
