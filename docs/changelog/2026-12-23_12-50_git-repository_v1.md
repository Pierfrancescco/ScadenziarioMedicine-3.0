# Changelog — Inizializzazione Repository Git e GitHub (`v1`)

**Data:** 2026-12-23 12:50  
**Modulo:** `git-repository`  
**Stato:** Completato

## Obiettivo
Inizializzare il repository Git locale sul branch `main`, proteggere l'ambiente virtuale e i dati sanitari personali tramite `.gitignore`, eseguire il commit iniziale e creare il repository remoto pubblico su GitHub (`ScadenziarioMedicine-3.0`).

## File coinvolti
- `.gitignore` *(creato)*
- `docs/changelog/2026-12-23_12-50_git-repository_v1.md` *(creato)*

## Modifiche apportate
1. Creato `.gitignore` per escludere `.venv/`, cache Python (`__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`), file `.env`, database locali (`*.db`, `*.sqlite`, `*.sqlite3`), `backups/`, `csv/` e `pdf/`.
2. Inizializzato il repository Git locale su branch `main` (`git init -b main`).
3. Eseguito il commit iniziale dei file di progetto non esclusi (`agents.md`, `.gitignore`, `Immagini/`, `project/`, `resource.qrc`, `ui/`, `docs/changelog/`).
4. Creato il repository remoto pubblico `Pierfrancescco/ScadenziarioMedicine-3.0` su GitHub e collegato come `origin` con push del branch `main`.
