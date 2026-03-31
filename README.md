# Project Notes: BLE-Aruco Stylus Tracker (v1.0.0)

Documentazione tecnica e manuale d'uso per il sistema di stima della posa a 6 gradi di libertà (6DOF).
Progetto sviluppato per il tracking spaziale di uno stilo basato su icosaedro troncato, con attivazione BLE e camera industriale Basler.

---

## 1. Panoramica del Flusso di Lavoro

Il sistema è progettato per operare in tempo reale, acquisendo la posizione di un tool fisico e traducendola in coordinate nello spazio o in base robot. Il ciclo di vita del dato è il seguente:
1. Il sistema si inizializza leggendo i parametri da `config/config.yaml`.
2. Il modulo BLE si mette in ascolto dell'ESP32.
3. Alla pressione del trigger fisico, parte l'acquisizione multi-thread dalla camera Basler.
4. L'immagine passa al modulo di visione: i marker vengono rilevati, filtrati e fusi in un'unica posa stabile.
5. Il dato viene salvato in CSV/JSON e proiettato a schermo per il debug.

Tempi di elaborazione software registrati a 50Hz:
- Tempo di calcolo medio: 280 ms
- Tempo minimo: 98 ms
- Tempo massimo: 426 ms
- Errore spaziale medio: 1.473 mm (statico) / 4.795 mm (dinamico)

---

## 2. Architettura del Codice e Moduli Principali

Il codice è modulare e divide nettamente la gestione hardware (services) dalla logica matematica pura (core). L'entry point del sistema è `main.py`, situato nella root di `src/`.

### Directory: src/services/ (Gestione Hardware e I/O)
Questa cartella gestisce tutto ciò che entra o esce dal sistema.
- /ble: Gestisce il client Bluetooth. Si occupa di mantenere la connessione con l'ESP32 e di sollevare gli eventi di trigger quando l'operatore preme il pulsante sullo stilo.
- /capture: Contiene le classi per interfacciarsi con i dispositivi ottici. Può acquisire direttamente dalla Basler, da una webcam standard, o simulare l'acquisizione pescando immagini statiche dalla cartella `image_to_be_used/` (utile per lo sviluppo senza hardware).
- /pose: Contiene `ico_processor.py`. Questo è il modulo "ponte" che prende i frame grezzi dal modulo capture e li passa al motore di visione nel `core`, gestendo il flusso dei dati.

### Directory: src/core/ (Logica Algoritmica)
Qui risiede il motore matematico del sistema, suddiviso in tre aree:
- /vision/api.py: Contiene la funzione vitale `estimate_truncated_ico_from_image`. I suoi compiti sono: 
  1. Individuare i marker ArUco.
  2. Applicare il "cornerSubPix" per raffinare la posizione degli angoli a livello sub-pixel.
  3. Risolvere il problema PnP per calcolare la trasformazione ottica di ogni singola faccia.
- /geometry/geometry.py: Contiene la funzione `average_poses`. Prende le pose grezze dalla vision API e le "pulisce". Scarta i marker con un'inclinazione prospettica superiore a 60 gradi, elimina gli outlier (marker che sballano per il fenomeno del "flipping") e calcola una media pesata. Il peso è basato sull'area: un marker più grande (e quindi più frontale/vicino) peserà molto di più nella stima del centro rispetto a uno laterale.
- /robot: Contiene funzioni come `transform_camera_to_robot`, necessarie per convertire la posa ottica locale nel sistema di riferimento globale del manipolatore COMAU.
- /vision/viz.py: Disegna l'overlay grafico per il debug. Colora i marker di verde (validi), giallo (scartati per angolo) o rosso (scartati per anomalia spaziale) e disegna gli assi sulla punta dello stilo.

### Directory: src/snippet/ e src/utils/ (Tool di Supporto)
- gen_ico_transform.py: Uno degli script più importanti per la manutenzione. Genera il "Digital Twin" dell'icosaedro. Calcola matematicamente le coordinate 3D di ogni faccia e applica gli offset fisici di stampa 3D (come i 2mm di profondità degli slot dei marker). L'output è salvato in `transforms_final.json`.
- utils: Contiene script minori, ad esempio per il caricamento in memoria della matrice di calibrazione della camera.

---

## 3. Struttura dei Dati e Configurazione

- /config/config.yaml: Il pannello di controllo. Da qui si modificano l'IP della camera, la scelta del solido, le logiche di filtraggio marker, l'abilitazione del debug visivo e il mock della telecamera (impostando `capture.simulate_camera: true`).
- /calibration: Contiene `calib_data.npz` (parametri intrinseci della Basler) e `transforms.json` (le matrici che collegano ogni singola faccia dell'icosaedro al suo centro geometrico). Contiene anche script ausiliari per generare i pattern ChArUco in formato SVG.
- /captures: Cartella generata a runtime. Ogni sessione crea una sottocartella timestampata contenente i frame catturati, i frame di overlay per il debug e i file CSV/JSON finali con le coordinate della punta dello stilo.
- /system_analysis: Ambiente dedicato ai test. Contiene log e grafici per analizzare l'accuratezza e la ripetibilità del sistema confrontando i dati dell'icosaedro con una board ChArUco fissa usata come Ground Truth.

---

## 4. Note di Manutenzione

Attenzione al posizionamento fisico dei marker:
L'algoritmo fa totale affidamento sull'accoppiamento tra l'ID del marker e la sua posizione nello spazio CAD. Se lo stilo viene smontato, danneggiato o se un marker viene incollato con un orientamento ruotato rispetto all'originale, le stime di posa falliranno. 
In caso di re-assemblaggio hardware, è necessario modificare le coordinate nello script `gen_ico_transform.py` e rigenerare il file JSON di trasformazione.

---
License
All rights reserved.

This software and all associated files are the exclusive property of Angelo Milella - COMAU.
Unauthorized copying, modification, distribution, or use of this software, via any medium, is strictly prohibited.
For inquiries about licensing, please contact: angelo_milella_dev@yahoo.com.