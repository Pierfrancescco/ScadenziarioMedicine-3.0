# Changelog — Tassonomia Anatomo-Clinica CSV (`Zone.csv`, `Esami.csv`, `Analisi.csv`) (`v1`)

**Data:** 2026-12-27 11:20  
**Modulo:** `csv-analisi-taxonomy`  
**Stato:** Completato

## Obiettivo
Rigenerare `csv/Zone.csv` e `csv/Esami.csv` secondo la classificazione di `Excel/Mappa Anatomica ed Esami Clinici - Anatomopatologia.xlsx` (mantenendo retrocompatibilità con `csv/Analisi.csv`) e aggiungere la riga di intestazione a `csv/Analisi.csv` previo backup.

## File coinvolti
- `backups/csv_<timestamp>/` *(backup preventivo di tutti i CSV)*
- `csv/Zone.csv` *(rigenerato: `Macro-Area;Distretto Specifico`)*
- `csv/Esami.csv` *(rigenerato: `Categoria`)*
- `csv/Analisi.csv` *(aggiunta riga intestazione in testa)*
- `docs/changelog/2026-12-27_11-20_csv-analisi-taxonomy_v1.md` *(creato)*

## Verifica eseguita
- Verifica integrità backup, numero colonne uniforme, assenza di header duplicati e righe vuote su `Zone.csv`, `Esami.csv` e `Analisi.csv`.
