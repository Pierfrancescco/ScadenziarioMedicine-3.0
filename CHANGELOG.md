# Changelog

Tutte le modifiche rilevanti di **Scadenziario Salute** sono documentate in questo file secondo il formato *Keep a Changelog* e *Semantic Versioning*.

## [v3.1.0] - 2026-12-31

### Aggiunto
- **Cartelle PDF per singolo Titolare:** associazione persistente su SQLite di cartelle esterne dedicate per Farmaci, Analisi e Visite (scalabile a N utenti), condivisa tramite `TitolareFolderController`.
- **Invio email immediato in background & Auto-attivazione Task Windows:** invio asincrono protetto da lock al salvataggio di Farmaci, Analisi e Visite senza duplicati, flag headless `--notify-only` e verifica/registrazione automatica del task pianificato Windows alle `08:00`.
- **Atomizzazione campi Visite e Analisi:** separati `Medico` e `Struttura` nelle Visite Specialistiche e aggiunto campo/colonna `Struttura` nelle Analisi (inclusi nei promemoria email, su DB e su CSV).
- **Sincronizzazione automatica DB → CSV:** nuovo modulo `core/csv_sync.py` che esporta atomicamente in `utf-8-sig` (pronto per Excel) `scadenziario.csv`, `elenco-farmaci.csv`, `Analisi.csv` e `visite.csv` ad ogni salvataggio, modifica o eliminazione.
- **Versionamento centralizzato:** introdotto `core/version.py` (`__version__`) sincronizzato con `windowTitle` di `MainWindow` e `AppUserModelID` Windows.

### Modificato
- **Build Windows `--onedir`:** passaggio di `scripts/build_exe.ps1` da `--onefile` a `--onedir` (avvio ridotto da ~17s a `< 1s`, senza finestra terminale e con icona `Caduceo.ico`).
- Aggiunti `<tabstops>` espliciti in `ui/inserisci-visita.ui` e `ui/elenco-farmaci.ui`, virgolette sui percorsi QSS `url("...")` e logging esplicito in `main.py`.

### Risolto
- Rimossa la colonna legacy `medico_struttura` dalla tabella `visite` con migrazione sicura e backup WAL-safe.
- Protetta la validazione `editingFinished` della cartella titolare quando l'utente clicca *Annulla*.

## [v3.0.0] - 2026-12-27

### Aggiunto
- Prima versione completa di **Scadenziario Salute** (Python 3.15 + PyQt6 + Peewee/SQLite WAL): Tab **Farmaci**, **Analisi** (con mappatura anatomica a cascata e pulsanti `+` anti-duplicato) e **Visite Specialistiche**.
- Notifiche email SMTP Gmail (preavviso configurabile Farmaci + 6 fasi e annullamento per Analisi e Visite), dialogo credenziali SMTP con *Mostra password* e archiviazione PDF con deduplica SHA-256.
- Layout responsive in `ui/main.ui`, tooltip completi su tutti i widget, hardening completo QA e prima build eseguibile Windows con icona `Caduceo.ico`.
