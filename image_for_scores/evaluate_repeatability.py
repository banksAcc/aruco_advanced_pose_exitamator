import sys
import cv2 as cv
import numpy as np
import csv
from pathlib import Path

# --- SETUP DEL PYTHON PATH ---
# 1. Trova la cartella assoluta in cui si trova QUESTO script
current_dir = Path(__file__).resolve().parent

# 2. Punta alla cartella 'src' (aggiusta il nome se la tua cartella si chiama diversamente)
src_dir = current_dir.parent / "src"

# 3. Aggiungi 'src' in cima alla lista dei percorsi di Python
sys.path.insert(0, str(src_dir))

# --- IMPORT DAL TUO DOMINIO ---
# Sostituisci questi import con i percorsi corretti del tuo progetto
from core.vision.api import estimate_truncated_ico_from_image
from utils.utils import load_camera_calibration, load_ico_transforms, load_config
from utils.config_models import AppConfig

def process_repeatability_test(
    image_folder: str, 
    calib_file: str, 
    ico_transform_file: str, 
    output_csv: str,
    cfg_object: AppConfig # Passa qui il tuo AppConfig reale
):
    # --- 1. CONFIGURAZIONE CHARUCO BOARD ---
    SQUARES_X = 12
    SQUARES_Y = 9
    SQUARE_LENGTH = 30  # Metri
    MARKER_LENGTH = 22  # Metri
    
    # Assumiamo DICT_5X5 basandoci sulla scritta in basso nell'immagine
    aruco_dict = cv.aruco.getPredefinedDictionary(cv.aruco.DICT_5X5_250)
    
    # Creazione della board
    board = cv.aruco.CharucoBoard((SQUARES_X, SQUARES_Y), SQUARE_LENGTH, MARKER_LENGTH, aruco_dict)
    
    # Setup del detector per OpenCV 4.7+
    charuco_detector = cv.aruco.CharucoDetector(board)

    # --- 2. CONFIGURAZIONE ICOSAEDRO ---
    pose_cfg = cfg_object.pose.ico
    dict_name = pose_cfg.dictionary
 
    # Conversione mm -> metri
    marker_size = float(pose_cfg.marker_size_mm) / 1000.0 
        

    # --- 3. CARICAMENTO CALIBRAZIONE E TRASFORMAZIONI ---
    print(f"Caricamento calibrazione da: {calib_file}")
    K, dist = load_camera_calibration(calib_file)
    
    print(f"Caricamento trasformazioni icosaedro da: {ico_transform_file}")
    transforms = load_ico_transforms(ico_transform_file)

    # Prepara la lista delle immagini tiff
    image_paths = sorted(Path(image_folder).glob('*.tiff'))
    if not image_paths:
        print(f"Nessuna immagine .tiff trovata in {image_folder}")
        return

    # --- 4. PREPARAZIONE FILE CSV ---
    with open(output_csv, mode='w', newline='') as f:
        writer = csv.writer(f)
        # Intestazione del CSV
        writer.writerow([
            'filename',
            'charuco_found', 'charuco_rvec_x', 'charuco_rvec_y', 'charuco_rvec_z', 
            'charuco_tvec_x', 'charuco_tvec_y', 'charuco_tvec_z',
            'ico_found', 'ico_rvec_x', 'ico_rvec_y', 'ico_rvec_z', 
            'ico_tvec_x', 'ico_tvec_y', 'ico_tvec_z'
        ])

        # --- 5. LOOP SUI FRAME ---
        for img_path in image_paths:
            print(f"Elaborazione: {img_path.name}")
            
            # Lettura immagine
            img = cv.imread(str(img_path))
            if img is None:
                print(f"Impossibile leggere {img_path.name}, salto.")
                continue
                
            gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)

            # Variabili per memorizzare i risultati del frame corrente
            c_rvec, c_tvec = None, None
            i_rvec, i_tvec = None, None
            charuco_ok, ico_ok = False, False

            # === STIMA POSA CHARUCO (GROUND TRUTH) ===
            charuco_corners, charuco_ids, marker_corners, marker_ids = charuco_detector.detectBoard(gray)
            
            # Servono almeno 4 angoli per una posa stabile
            if charuco_ids is not None and len(charuco_ids) >= 4:
                # Match dei punti 2D (immagine) con i punti 3D (modello della board)
                obj_points, img_points = board.matchImagePoints(charuco_corners, charuco_ids)
                
                # Calcolo della posa
                success, rvec, tvec = cv.solvePnP(obj_points, img_points, K, dist)
                if success:
                    c_rvec = rvec.flatten()
                    c_tvec = tvec.flatten()
                    charuco_ok = True

            # === STIMA POSA ICOSAEDRO ===
            try:
                # Chiamata alla tua API, replicando la logica dello snippet fornito
                result = estimate_truncated_ico_from_image(
                    image=img,
                    K=K,
                    dist=dist,
                    transforms=transforms,
                    aruco_dict=dict_name,
                    marker_size=marker_size,
                    cfg=cfg_object, # L'oggetto config reale
                    T_base_cam=None, # Nessuna matrice base_cam necessaria qui
                    return_overlay=False # False per velocizzare l'elaborazione batch
                )
                
                tip_cam = result["tip_in_camera"]
                
                # Convertiamo la matrice di rotazione in rvec (Rodrigues) per coerenza
                rvec_cam, _ = cv.Rodrigues(tip_cam["R"])
                i_rvec = rvec_cam.flatten()
                i_tvec = tip_cam["tvec"].flatten()
                ico_ok = True
                
            except Exception as e:
                print(f"  [!] Fallita stima icosaedro su {img_path.name}: {e}")


            # === SCRITTURA SU CSV ===
            # Formattiamo i dati gestendo i casi in cui la stima è fallita (None)
            row = [img_path.name]
            
            # Dati Charuco
            row.append(int(charuco_ok))
            if charuco_ok:
                row.extend([c_rvec[0], c_rvec[1], c_rvec[2], c_tvec[0], c_tvec[1], c_tvec[2]])
            else:
                row.extend(['', '', '', '', '', ''])
                
            # Dati Icosaedro
            row.append(int(ico_ok))
            if ico_ok:
                row.extend([i_rvec[0], i_rvec[1], i_rvec[2], i_tvec[0], i_tvec[1], i_tvec[2]])
            else:
                row.extend(['', '', '', '', '', ''])
                
            writer.writerow(row)

    print(f"\nElaborazione completata. Risultati salvati in: {output_csv}")

# --- ESEMPIO DI UTILIZZO ---
if __name__ == "__main__":
    
    cfg = load_config(Path("../config/config.yaml"))
    
    FOLDER = "./Ex_15K_Gn_120" # Cartella con i tuoi file .tiff
    CALIB = "../calibration/calib_data.npz"
    TRANSFORMS = "../calibration/transforms.json" # o estensione usata dal tuo sistema
    OUTPUT = "./results_repeatability.csv"
    
    # Decommenta per eseguire
    process_repeatability_test(FOLDER, CALIB, TRANSFORMS, OUTPUT, cfg)