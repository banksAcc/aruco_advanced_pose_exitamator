# Project Notes: BLE-Aruco Stylus Tracker (v1.0.0)

Documentazione tecnica e manuale d'uso per il sistema di stima della posa a 6 gradi di libertà (6DOF).
Progetto sviluppato per il tracking spaziale di uno stilo basato su icosaedro troncato, con attivazione BLE e camera industriale Basler.

---

## 1. Panoramica del Flusso di Lavoro

Il sistema è progettato per operare in tempo reale, acquisendo la posizione di un tool fisico e traducendola in coordinate nello spazio o in base robot. Il ciclo di vita del dato è il seguente:
1. Il sistema si inizializza leggendo i parametri da `config/config.yaml`
2. Il modulo BLE si mette in ascolto dell'ESP32.
3. Alla pressione del trigger fisico, parte l'acquisizione multi-thread dalla camera Basler.
4. L'immagine passa al modulo di visione: i marker vengono rilevati, filtrati e fusi in un'unica posa stabile.
5. Il dato viene salvato in CSV/JSON e proiettato a schermo per il debug.

Tempi di elaborazione software registrati a 50Hz:
- Tempo di calcolo medio: 280 ms
- Tempo minimo: 98 ms
- Tempo massimo: 426 ms
- Errore spaziale medio: 1.473 mm (statico) / 4.795 mm (dinamico)

<table width="100%" border="0">
  <tr>
    <td align="left" width="23%">
      <img src="src/debug/frame_000011_20260204_223833_overlay.png" width="100%">
    </td>
    <td align="center" width="42%">
      <img src="src/debug/4_distribuzione_errore.png" width="100%">
    </td>
    <td align="right" width="33%">
      <img src="src/debug/8_trajectory_3d.png" width="100%">
    </td>
  </tr>
</table>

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

## 4. Setup & Installation

Il sistema è stato sviluppato e validato su ambiente **Python 3.12.6**. È fortemente raccomandato l'utilizzo di un virtual environment isolato per evitare conflitti di dipendenze, in particolare per la gestione dei driver hardware (Pypylon e Bleak).

### Prerequisiti di Sistema
- Python 3.12.6 installato e aggiunto al PATH.
- [Optional] Pylon Camera Software Suite (necessaria a livello di OS per i driver nativi della telecamera Basler).

### Creazione dell'Ambiente e Installazione
1. Clonare il repository e navigare nella cartella root:

```bash
git clone https://github.com/banksAcc/aruco_advanced_pose_estimator
cd aruco_advanced_pose_estimator
```

2. Creare il Virtual Environment (chiamato venv):

```bash
python -m venv venv
```

3. Attivare l'ambiente (Windows):

```bash
.\venv\Scripts\activate
```

4. Installare le librerie necessarie e versioni:

```bash
pip install -r requirements.txt
```

Nota: il progetto richiede esplicitamente [opencv-contrib-python](https://pypi.org/project/opencv-contrib-python/4.9.0.80/) (e non il pacchetto base) per l'accesso ai moduli ArUco e ChArUco, oltre a scipy per le conversioni delle matrici di rotazione (angoli di Eulero Z-Y-Z del robot COMAU).

## 5. Esecuzione (utilizzo)

Prima di avviare il software, **verificare il setup hardware o impostare il mock di sistema** andando a modificare il file di [config](https://github.com/banksAcc/aruco_advanced_pose_estimator/blob/main/config/config.yaml).
Nello specifico il software può essere eseguito senza camera [Basler](https://www.baslerweb.com/en/shop/aca2040-90um/?gad_source=1&gad_campaignid=19103895560&gbraid=0AAAAADmcA2sHoCczCqmOveDmKttnJXG2f&gclid=Cj0KCQjwp7jOBhDGARIsABe7C4du2_gCAUYJvnqg_tULhedyzFwRyzTl6xHqLjpLWfXalBjZ5TEjLKEaAneUEALw_wcB) reale:

- Setup Simulato: impostare capture.simulate_camera: true. Il sistema pescherà i frame dalla cartella image_to_be_used/.
- Setup Fisico: Assicurarsi che l'ESP32 sia alimentato (per il trigger BLE) e che la camera Basler sia fisicamente connessa e accessibile, impostando tutti i parametri di accesso nella configurazione.

**Nota: la camera è gestibile tramite setup simulato, ma il trigger fisico via BLE è necessario. Se si vuole è possibile sviluppare un sistema per gestire questo processo e rendersi autonomi dall'hardware fisico.**

### Prova di funzionamento end-to-end

1. Accendere il set-up fisico (quindi collegare il filo rosso al '+' della board), osservare luci e schermo OLED:
[far riferimento alla documentazione nel repository associato](https://github.com/banksAcc/Veesion_Cube-Tool/tree/main/esp32)

2. Assicurarsi che l'ambiente virtuale sia attivo ed eseguire dalla root:

```bash
cd src
python main.py
```

Il software si connetterà ai servizi, aprirà l'interfaccia di debug visivo (se abilitata nel config) e resterà in ascolto del trigger per la cattura e il calcolo della posa. In fase di attivazione del trigger, produrrà l'output nella cartella definita in `capture.output_root`.

---

## 6. Note di Manutenzione

Attenzione al posizionamento fisico dei marker:
L'algoritmo fa totale affidamento sull'accoppiamento tra l'ID del marker e la sua posizione nello spazio CAD. Se lo stilo viene smontato, danneggiato o se un marker viene incollato con un orientamento ruotato rispetto all'originale, le stime di posa falliranno. 
In caso di re-assemblaggio hardware, è necessario modificare le coordinate nello script `snippet.gen_ico_transform.py` e rigenerare il file JSON di trasformazione.

Questo repository nasce come evoluzione della sua prima versione in cui è possibile consultare la stuttra del codice associata ad una figura solida tipologia cubica ed è possibile consultare il codice del trigger BLE caricato sull'esp32 tramite IDE Arduino.

[Qui il repository](https://github.com/banksAcc/Veesion_Cube-Tool)

---
License
All rights reserved.

This software and all associated files are the exclusive property of Angelo Milella - COMAU.
Unauthorized copying, modification, distribution, or use of this software, via any medium, is strictly prohibited.
For inquiries about licensing, please contact: [Angelo Milella](mailto:angelo_milella_dev@yahoo.com) or [Stefano Grossi](mailto:stefano.grossi@comau.com)