# Changelog: Fix completi QA & Layout Responsive Qt

- **Data e ora:** 2026-12-27 15:45
- **Moduli:** `notify_expirations.py`, `storage/database.py`, `core/notifications.py`, `core/attachments.py`, `core/ignore_list.py`, `core/services.py`, `core/analisi_notifications.py`, `core/visite_notifications.py`, `ui/main.ui`, `ui/ui_loader.py`, `ui/main_window.py`, `ui/nuovo_farmaco_dialog.py`, `ui/elenco_farmaci_dialog.py`, `ui/inserisci_ricetta_dialog.py`, `ui/inserisci_analisi_dialog.py`, `ui/inserisci_visita_dialog.py`, `tests/test_error_handling.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
### Critici
1. **`notify_expirations.py`**: aggiunto `timeout=30` a `smtplib.SMTP_SSL(...)` per prevenire blocchi indefiniti del task pianificato.
2. **`storage/database.py`**: sostituito `shutil.copy2` con `sqlite3.Connection.backup()` in `backup_database()` per garantire backup consistenti in modalità WAL.
3. **`core/notifications.py`**: gestiti `OSError`/`UnicodeDecodeError` in `_parse_dotenv()` e protetti i cast `int(...)` di `SMTP_PORT` e `NOTIFY_DAYS_BEFORE` con fallback sicuri (`465`, `7`).

### Medi
4. **`core/notifications.py`**: `save_smtp_credentials()` ora rimuove automaticamente gli spazi interni dalla Password per le app Google, valida `"@"` su `SMTP_USER`, rifiuta `\r`/`\n` e salva `.env` in modo atomico (`os.replace`).
5. **`notify_expirations.py`**: isolate le 3 sezioni (`Farmaci`, `Analisi`, `Visite`) in blocchi `try/except` indipendenti con tracciamento `had_errors`.
6. **Dialog UI**: aggiunta gestione esplicita di `FileNotFoundError` e `Exception` (con logging e `QMessageBox.critical`) in `ui/nuovo_farmaco_dialog.py`, `ui/elenco_farmaci_dialog.py` e `ui/inserisci_ricetta_dialog.py`.
7. **`core/attachments.py`**: verificato `candidate.resolve().parent == target_resolved` per impedire path traversal relativi in `archive_pdf()`.
8. **`ui/main.ui`**: rifattorizzata la finestra principale con layout Qt nativi responsive (`QVBoxLayout`/`QHBoxLayout` su `centralwidget`, `mainFrame`, `frameTabWidget`, tutte e 3 le tab e `frameBtn`), dimensione iniziale `1440x860` e minima `1024x680`, preservando tutti i `toolTip`, QSS e la modifica in Qt Designer.
9. **`core/ignore_list.py`**: `save_ignored_farmaci()` ora usa `csv.writer` con `newline=""`.

### Minori
10. **Riduzione duplicazione**: estratti `select_appointment_reminder_stage()` in `core/analisi_notifications.py` (riusato in `core/visite_notifications.py`) e `browse_pdf_file()` in `ui/ui_loader.py` (riusato nei 3 dialog con allegati PDF).
11. **`core/services.py`**: `parse_date_flexible()` converte esplicitamente `datetime` in `date`.
12. **`ui/main_window.py`**: `_open_pdf()` verifica il valore di ritorno di `QDesktopServices.openUrl()` mostrando un avviso in italiano in caso di fallimento.
13. **Pulizia file orfani**: rimosso `ui/seleziona-prescrizione.ui` (non referenziato).

## Verifiche
- Aggiunti nuovi test in `tests/test_error_handling.py` (totale suite: 29 test).
- Verifica caricamento di tutti i 7 file `.ui` attivi con `PyQt6.uic.loadUi`, 0 tooltip mancanti e ridimensionamento responsive (`1024x680` e `1920x1080`) in modalità `offscreen`.
- Seconda revisione completa secondo `Agents/Senior QA Engineer e Code Reviewer esperto.md`.
