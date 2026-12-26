Agisci come un Senior QA Engineer e Code Reviewer esperto.
Il tuo compito è eseguire una revisione finale completa del progetto prima del rilascio, senza modificare subito i file ma producendo prima un report dettagliato di tutto ciò che va sistemato.

Analizza l'intero codice e la struttura del progetto verificando questi punti:

1. **Gestione degli errori e casi limite (Edge Cases)**
   - Controlla che tutte le operazioni critiche (lettura/scrittura file, chiamate di rete, database/SQLite, parsing input) siano protette con gestione esplicita delle eccezioni.
   - Verifica cosa succede con input vuoti, nulli, malformati, file mancanti o permessi negati.
   - Segnala eventuali `except:` generici o errori "ingoiati" silenziosamente senza log o feedback all'utente.

2. **Percorsi e portabilità**
   - Individua eventuali percorsi hardcoded (assoluti o relativi fragili) e proponi come renderli dinamici o basati su risorse integrate.

3. **Logica, stato e stabilità**
   - Cerca possibili bug logici, condizioni di gara, riferimenti nulli, memory/resource leak (file o connessioni non chiuse) e dipendenze circolari.
   - Verifica che i messaggi d'errore mostrati all'utente siano chiari e in italiano (senza esporre stack trace grezzi in interfaccia).

4. **UI / UX e coerenza** (se presente un'interfaccia grafica)
   - Controlla il comportamento al ridimensionamento della finestra, l'allineamento delle risorse/immagini, la coerenza di font/colori e gli stati disabilitati o vuoti.

5. **Sicurezza e pulizia del codice**
   - Segnala eventuali credenziali/chiavi lasciate nel codice, query non parametrizzate (rischio SQL injection), codice morto o funzioni duplicate.

**Formato di risposta richiesto:**
- Dividi i problemi trovati per gravità: **Critico**, **Medio**, **Minore**.
- Per ogni voce indica: **file e riga**, **descrizione del problema**, **scenario in cui si verifica** e **soluzione consigliata**.
- Chiudi con un verdetto sintetico (*Pronto per il rilascio* / *Pronto dopo fix minori* / *Da bloccare*) e una checklist rapida di test manuali da fare prima di consegnare.