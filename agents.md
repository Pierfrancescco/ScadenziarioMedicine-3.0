# agents.md — Scadenziario Salute (Greenfield Python)

## Obiettivo
Costruire da zero una nuova applicazione Python per la gestione di ricette/farmaci, analisi mediche, titolari e allegati PDF, orchestrando agenti in Antigravity. Il vecchio codice C++ non va replicato né rifattorizzato: va usato solo come riferimento di dominio e come sorgente per un eventuale importatore una tantum dei CSV storici.
Il percorso del progetto creato in c++ è: G:\Laboratori\Laboratorio C++\ScadenziarioMedicine

## Stack e vincoli tecnici
- Python 3.15+ con ambienti virtuali (`venv`).
- Architettura modulare: `core/` (logica pura, zero dipendenze UI), `storage/` (SQLite + importer CSV legacy), `ui/` (interfaccia), `tests/`.
- Configurazione esterna (file JSON/env) per cartelle dati, PDF e backup; zero percorsi hardcoded.
- Scritture sicure: transazioni DB, backup prima di import/export, gestione esplicita di errori e permessi.

## Ruoli degli agenti
1. **Agente Product & Spec**: definisce entità, stati (es. ritirato/da ritirare, esito presente), regole di calcolo scadenze e flussi utente.
2. **Agente Data & Importer**: progetta lo schema SQLite e un modulo `import_legacy_csv.py` isolato per assorbire i vecchi file (gestendo disallineamenti di colonne, `\r\n` e separatori `;`/`,`).
3. **Agente Core & Attachments**: implementa servizi di dominio, validazione, deduplica PDF `(1).pdf` e rinomina sicura.
4. **Agente UI**: costruisce l'interfaccia (tab farmaci, tab analisi, filtri per titolare, anteprima/apertura PDF) collegata solo ai servizi di `core/`.
5. **Agente QA**: scrive test su casi limite (record orfani, PDF mancanti, date non valide, import ripetuto idempotente).

## Regole di collaborazione
- Non modificare i contratti tra `core/` e `ui/` senza aggiornare prima i test.
- Preferire funzioni piccole e tipizzate (`dataclasses` / `typing`).
- Ogni modifica a import/export deve essere idempotente e reversibile.

## Ad ogni agente va dato:
1. Accesso completo al filesystem locale per la creazione di cartelle di progetto, configurazione, database SQLite e allegati.
2. Capacità di leggere e scrivere file di configurazione (JSON/env), script Python, script SQL e documentazione (markdown).
3. Accesso in lettura ai CSV storici di dominio e ai file PDF di referti medici.

## Ad ogni operazione modifica del progetto o dei singoli moduli crea un file Markdown che ne descriva sinteticamente il contenuto in modo che rimanga traccia storica delle modifiche effettuate. 
Questi file devono essere mantenuti aggiornati al termine di ogni operazione. Tali file saranno posizionati in una cartella apposita denominata `docs/changelog`. 

## Flusso di Lavoro Obbligatorio (Plan-and-Execute / Approvazione Preventiva)

Prima di scrivere, modificare o eliminare qualsiasi file di codice, configurazione o dato, **ogni agente DEVE seguire rigorosamente questa procedura**:

1. **Analisi della richiesta**: comprendere l'obiettivo, i vincoli e verificare l'impatto sui moduli esistenti (inclusi i contratti tra `core/`, `storage/` e `ui/`).
2. **Stesura del Piano di Implementazione (Implementation Plan)**: presentare in modo conciso e strutturato:
   - **Obiettivo**: cosa verrà fatto.
   - **File coinvolti**: elenco esatto dei file da creare, modificare o eliminare.
   - **Logica e passi operativi**: breve descrizione delle modifiche previste (classi, funzioni, schema dati, dipendenze esterne).
   - **Rischi / Dipendenze**: eventuali impatti collaterali, nuovi pacchetti da installare o necessità di migrazione dati.
   - **Strategia di verifica**: come verranno testate le modifiche.
3. **Richiesta di Conferma (Human-in-the-Loop)**: fermarsi esplicitamente e chiedere all'utente:
   > *"Confermi questo piano di implementazione? Posso procedere?"*
4. **Blocco esecutivo**: **NON** eseguire alcuna modifica, comando distruttivo o installazione di pacchetti fino a quando l'utente non fornisce un'approvazione esplicita (es. "ok", "procedi", "approvato"). Se l'utente chiede variazioni, aggiornare il piano e richiedere nuovamente conferma.
5. **Esecuzione e Riepilogo**: una volta approvato, eseguire solo quanto concordato nel piano. Se durante lo sviluppo emerge un imprevisto che richiede modifiche fuori piano, fermarsi e chiedere una nuova approvazione. 
Al termine dell'esecuzione del piano di implementazione, ogni agente dovrà aggiornare il file Markdown del piano di implementazione con il riepilogo delle modifiche apportate e i risultati ottenuti. Inserisci il file Markdown aggiornato nella cartella `docs/changelog` con nome `<data-ora>_<nome-modulo>_v<numero-revisione-operazione>.md`
## io parlo soltanto italiano!!!
