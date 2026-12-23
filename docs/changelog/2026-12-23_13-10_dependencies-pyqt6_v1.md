# Changelog — Installazione `PyQt6` (`v1`)

**Data:** 2026-12-23 13:13  
**Modulo:** `dependencies-pyqt6`  
**Stato:** Completato

## Obiettivo
Installare `PyQt6` nell'ambiente virtuale `.venv` per lo sviluppo dell'interfaccia grafica e tracciare la dipendenza in `requirements.txt`.

## File coinvolti
- `requirements.txt` *(creato)*
- `docs/changelog/2026-12-23_13-10_dependencies-pyqt6_v1.md` *(creato)*

## Modifiche apportate
1. Installato `PyQt6==6.12.2` (con `PyQt6-Qt6==6.12.1` e `PyQt6-sip==13.13.2`) in `.venv`.
2. Creato `requirements.txt` con `PyQt6==6.12.2`.

## Verifica eseguita
- `.\.venv\Scripts\python.exe -c "from PyQt6 import QtCore, QtWidgets; print('PyQt6:', QtCore.PYQT_VERSION_STR, 'Qt:', QtCore.QT_VERSION_STR)"` → `PyQt6: 6.12.2 Qt: 6.12.0`
- `.\.venv\Scripts\pip.exe list` → confermati `PyQt6 6.12.2`, `PyQt6-Qt6 6.12.1`, `PyQt6_sip 13.13.2`.
