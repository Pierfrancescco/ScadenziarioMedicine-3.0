# Changelog: Scheda iniziale Farmaci all'avvio

- **Data e ora:** 2026-12-27 13:33
- **Modulo:** `ui/main.ui`, `ui/main_window.py`
- **Versione operazione:** `v1`

## Modifiche effettuate
1. **`ui/main.ui`**:
   - Impostata la proprietà `currentIndex` a `0` su `tabWidget` (scheda **Farmaci**) e su `stackedBottoni` (pagina pulsanti `pageBtnFarmaci`).
2. **`ui/main_window.py`**:
   - In `MainWindow.__init__`, forzato `self.tabWidget.setCurrentIndex(0)` e `self._on_tab_changed(0)` all'avvio, così l'applicazione apre sempre sulla scheda **Farmaci** anche qualora `main.ui` venga salvato da Qt Designer su un'altra scheda.

## Verifiche
- Verifica caricamento `ui/main.ui` via `PyQt6.uic.loadUi` (`tabWidget.currentIndex() == 0`, `stackedBottoni.currentIndex() == 0`).
- Esecuzione completa della suite di test `unittest`.
