# Changelog: Sincronizzazione automatica DB → CSV (pronti per Excel)

- **Data e ora:** 2026-12-31 15:50
- **Moduli:** `core/csv_sync.py`, `ui/main_window.py`, `tests/test_error_handling.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **Nuovo modulo `core/csv_sync.py`**:
   - Implementati `export_ricette_csv`, `export_farmaci_csv`, `export_analisi_csv` (9 colonne, inclusa `struttura`) ed `export_visite_csv` (10 colonne, inclusi `medico` e `struttura`).
   - Scrittura atomica (`*.tmp` + `os.replace`) in `utf-8-sig` (UTF-8 con BOM per apertura immediata in Excel con caratteri accentati) e gestione sicura di `OSError` se il file è aperto in Excel.
2. **`ui/main_window.py`**:
   - Aggiunti `_sync_farmaci_csv()`, `_sync_analisi_csv()` e `_sync_visite_csv()` richiamati automaticamente dopo ogni inserimento, modifica, cambio stato *Ritirato* o eliminazione.
3. **Riallineamento immediato**:
   - Esportati tutti i dati correnti da `Sqlite/scadenziario.db` in `csv/scadenziario.csv`, `csv/elenco-farmaci.csv`, `csv/Analisi.csv` (19 record con 10 strutture valorizzate) e `csv/visite.csv`.
4. **Test & Build**:
   - Aggiunto `test_csv_sync_exports_all_sections_utf8_sig` (`36/36` test superati), ricompilato `--onedir`, copiati `ScadenziarioSalute.exe` + `_internal/` nella root e creato commit locale su `main`.
