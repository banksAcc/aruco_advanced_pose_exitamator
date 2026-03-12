import sys
import cv2 as cv
import numpy as np
import csv
from pathlib import Path
from dataclasses import replace

# --- DEFINISCI GLI OFFSET DI AGGIUSTAMENTO (in metri) ---
# Modifica questi valori per traslare gli assi della board
OFFSET_X = 0 # IN MM ASSE ROSSO
OFFSET_Y = 0 # IN MM ASSE VERDE 
OFFSET_Z = 0    # 0mm

# --- SETUP PERCORSI ---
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
    cfg_object: AppConfig,
    save_debug_images: bool = True
):
    # --- 1. CONFIGURAZIONE CHARUCO ---
    SQUARES_X, SQUARES_Y = 12, 9
    SQUARE_LENGTH, MARKER_LENGTH = 30, 22 
    aruco_dict = cv.aruco.getPredefinedDictionary(cv.aruco.DICT_5X5_250)
    board = cv.aruco.CharucoBoard((SQUARES_X, SQUARES_Y), SQUARE_LENGTH, MARKER_LENGTH, aruco_dict)
    charuco_detector = cv.aruco.CharucoDetector(board)

    # --- 2. CONFIGURAZIONE ICOSAEDRO ---
    pose_cfg = cfg_object.pose.ico
    dict_name = pose_cfg.dictionary
    marker_size = float(pose_cfg.marker_size_mm) / 1000.0 

    # --- 3. CARICAMENTO CALIBRAZIONE ---
    K, dist = load_camera_calibration(calib_file)
    transforms = load_ico_transforms(ico_transform_file)

    image_paths = sorted(Path(image_folder).glob('*.tiff'))
    output_img_dir = Path(image_folder) / "debug_overlay"
    if save_debug_images: output_img_dir.mkdir(exist_ok=True)

    # --- 4. PREPARAZIONE CSV (Solo x,y,z per Ico) ---
    with open(output_csv, mode='w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            'filename',
            'charuco_found', 'c_tx', 'c_ty', 'c_tz', 
            'ico_found', 'i_tx', 'i_ty', 'i_tz'
        ])

        for img_path in image_paths:
            img = cv.imread(str(img_path))
            if img is None: continue
            
            ico_ok, charuco_ok = False, False
            i_tvec, c_tvec = None, None
            
            # === 1. STIMA ICOSAEDRO + OVERLAY ===
            try:
                result = estimate_truncated_ico_from_image(
                    image=img,
                    K=K, dist=dist,
                    transforms=transforms,
                    aruco_dict=dict_name,
                    marker_size=marker_size,
                    cfg=cfg_object,
                    T_base_cam= np.eye(4),
                    return_overlay=True # Attivato per verifica visuale
                )
                
                # Prendiamo solo x, y, z della punta in camera
                i_tvec = result["tip_in_camera"]["tvec"]*1000 # mm
                ico_ok = True
                
                # Usiamo l'immagine con l'overlay dell'icosaedro per la board
                work_img = result["overlay"]
                
            except Exception as e:
                print(f"Errore Ico {img_path.name}: {e}")
                work_img = img.copy()

            # === 2. STIMA CHARUCO (su immagine con overlay ico) ===
            gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY) # Analisi su originale per precisione
            c_corners, c_ids, _, _ = charuco_detector.detectBoard(gray)
            
            if c_ids is not None and len(c_ids) >= 4:
                obj_p, img_p = board.matchImagePoints(c_corners, c_ids)
                success, rvec, tvec = cv.solvePnP(obj_p, img_p, K, dist)
                if success:
                    # 1. Converti il vettore di rotazione rvec in una matrice di rotazione 3x3
                    R, _ = cv.Rodrigues(rvec)

                    # 2. Definisci l'offset nel sistema di riferimento della BOARD (in metri)
                    # offset_board = [delta_x, delta_y, delta_z]
                    offset_board = np.array([OFFSET_X, OFFSET_Y, OFFSET_Z], dtype=np.float32).reshape(3, 1)

                    # 3. Ruota l'offset nel sistema di riferimento della CAMERA
                    offset_camera = R @ offset_board

                    # 4. Aggiungi l'offset ruotato al tvec originale
                    tvec_final = tvec.reshape(3, 1) + offset_camera

                    # Aggiorna tvec per il disegno e per il log
                    tvec = tvec_final.flatten() 
                    
                    c_tvec = tvec #* 1000 # Convertiamo in mm per il CSV
                    charuco_ok = True

                    # --- DISEGNO ASSI ---
                    # Usa tvec_final (o tvec appiattito) per disegnare gli assi spostati
                    cv.drawFrameAxes(work_img, K, dist, rvec, tvec, length=140, thickness=1)

            # === 3. SALVATAGGIO E LOG ===
            if save_debug_images:
                cv.imwrite(str(output_img_dir / f"out_{img_path.name}"), work_img)

            row = [img_path.name]
            row.extend([int(charuco_ok), *(c_tvec if charuco_ok else ['', '', ''])])
            row.extend([int(ico_ok), *(i_tvec if ico_ok else ['', '', ''])])
            writer.writerow(row)

    print(f"Completato. Immagini in: {output_img_dir}")

if __name__ == "__main__":
    
    cfg = load_config(Path("../config/config.yaml"))

    # Crei una nuova istanza di 'ico' con il valore aggiornato
    new_ico = replace(cfg.pose.ico, z_shift_tip=0.20377) #calcolata da cad

    # Sostituisci l'intero oggetto ico dentro la gerarchia (se anche pose è frozen)
    new_pose = replace(cfg.pose, ico=new_ico)
    cfg = replace(cfg, pose=new_pose)

    process_repeatability_test(
        "./img/move/tes", 
        "../calibration/calib_data.npz", 
        "../calibration/transforms.json", 
        "./out/move_results_12_03_500.csv", 
        cfg
    )