# ScadenziarioMedicine-3.0

Un piccolo programma da riga di comando per gestire le scadenze delle ricette e gli appuntamenti ambulatoriali. Richiede Python 3 e non necessita di librerie esterne.

```sh
python3 scadenziario.py aggiungi ricetta 2027-01-31 "Ricetta medicina"
python3 scadenziario.py aggiungi appuntamento 2027-02-15 "Visita ambulatoriale" --ora 09:30
python3 scadenziario.py elenca
python3 scadenziario.py elenca --tipo appuntamento
python3 scadenziario.py modifica ID --data 2027-02-16 --ora 10:00
python3 scadenziario.py elimina ID
```

Le date sono nel formato `AAAA-MM-GG`, gli orari nel formato `HH:MM`. Per modificare o eliminare una voce, sostituire `ID` con quello mostrato da `aggiungi` o `elenca`. La data di una ricetta rappresenta la sua scadenza.

I dati sono salvati in formato JSON, **in chiaro**, nel file `~/.scadenziario_medicine.json`, accessibile al solo utente quando creato dal programma. Proteggere il dispositivo e l'archivio: possono contenere dati sanitari. Per usare un altro file, indicarlo prima del comando, per esempio `python3 scadenziario.py --archivio /percorso/archivio.json elenca`.