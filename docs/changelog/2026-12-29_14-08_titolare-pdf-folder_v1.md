# Changelog: Cartella Ricette dedicata per singolo Titolare

- **Data e ora:** 2026-12-29 14:08
- **Moduli:** `storage/models.py`, `storage/database.py`, `storage/repository.py`, `core/services.py`, `ui/inserisci-ricetta.ui`, `ui/inserisci_ricetta_dialog.py`, `tests/test_farmaci_storage.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Database & Repository (`storage/`)**:
   - Aggiunta la colonna `cartella_pdf` al modello `Titolare` con migrazione automatica sicura (`ALTER TABLE titolari ADD COLUMN cartella_pdf VARCHAR(512) NOT NULL DEFAULT '';`) in `_ensure_schema_migrations()`.
   - Implementati `get_titolare_pdf_dir()` e `set_titolare_pdf_dir()` in `PeeweeFarmaciRepository` (scalabile a qualsiasi numero di utenti).
2. **Servizi (`core/services.py`)**:
   - Esposti `get_titolare_pdf_dir()` e `set_titolare_pdf_dir()` nel contratto `FarmaciRepository` e in `FarmaciService`.
3. **Interfaccia (`ui/inserisci-ricetta.ui` e `ui/inserisci_ricetta_dialog.py`)**:
   - Aggiunta la riga **Cartella Ricette** (`labelCartellaTitolare`, `lineEditCartellaTitolare`, `buttonCartellaTitolare` `"Scegli cartella..."`, tutti con `toolTip` in italiano) subito sotto **Titolare**.
   - Sincronizzata automaticamente al cambio titolare in `comboBoxTitolari` e utilizzata da `buttonInserisciPrescrizione` (`Sfoglia PDF...`) come cartella di apertura, con fallback sicuro su `pdf/prescrizioni` se non impostata o non più presente su disco.

## Verifiche
- Test unitario su salvataggio/lettura cartelle dedicate per più titolari + test offscreen di `InserisciRicettaDialog`.
- Audit XML `toolTip` su `ui/inserisci-ricetta.ui` (`0` mancanti) e suite completa `unittest`.
