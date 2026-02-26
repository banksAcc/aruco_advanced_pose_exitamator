import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

def analyze_relative_accuracy(path_folder_a, path_folder_b):
    # 1. Caricamento dei due dataset
    df_a = pd.read_csv(path_folder_a)
    df_b = pd.read_csv(path_folder_b)

    common_idx = df_a.index.intersection(df_b.index)
    df_a = df_a.loc[common_idx]
    df_b = df_b.loc[common_idx]

    mask = (df_a['charuco_found'] == 1) & (df_a['ico_found'] == 1) & \
           (df_b['charuco_found'] == 1) & (df_b['ico_found'] == 1)
    
    df_a_clean = df_a[mask].copy()
    df_b_clean = df_b[mask].copy()

    if df_a_clean.empty:
        print("Errore: Nessun frame coincidente trovato.")
        return

    c_cols = ['c_tx', 'c_ty', 'c_tz']
    i_cols = ['i_tx', 'i_ty', 'i_tz']

    # 3. Calcolo dello SPOSTAMENTO stimato
    delta_charuco = df_b_clean[c_cols].values - df_a_clean[c_cols].values
    delta_ico = df_b_clean[i_cols].values - df_a_clean[i_cols].values

    # Calcolo magnitudo spostamento reale (ChAruco)
    dist_charuco = np.linalg.norm(delta_charuco, axis=1)

    # 4. Calcolo dell'ERRORE
    error_vectors = delta_ico - delta_charuco
    euclidean_error = np.linalg.norm(error_vectors, axis=1)

    # 5. DataFrame Risultati
    err_df = pd.DataFrame(error_vectors, columns=['Err_X', 'Err_Y', 'Err_Z'])
    err_df['Euclidean_Err'] = euclidean_error
    err_df['Real_Move_GT'] = dist_charuco

    # --- VISUALIZZAZIONE ---
    fig = plt.figure(figsize=(16, 10))
    sns.set_style("whitegrid")

    # Grafico 1: Distribuzione Errore per Asse
    plt.subplot(2, 2, 1)
    sns.boxplot(data=err_df[['Err_X', 'Err_Y', 'Err_Z']], palette="Set2")
    plt.title('Discrepanza Spostamento per Asse')
    plt.ylabel('Errore [mm]')

    # Grafico 2: Errore Euclideo vs Spostamento Effettivo (CON LEGENDA)
    plt.subplot(2, 2, 2)
    plt.scatter(dist_charuco, euclidean_error, alpha=0.2, color='orange', label='Errore per Frame')
    plt.axhline(y=euclidean_error.mean(), color='red', linestyle='--', label=f'Errore Medio: {euclidean_error.mean():.3f}mm')
    plt.title('Errore 3D vs Entità dello Spostamento')
    plt.xlabel('Spostamento Reale ChAruco [mm]')
    plt.ylabel('Errore Euclideo [mm]')
    plt.legend(frameon=True, loc='upper left')

    # Grafico 3: Scatter Plot Errore X vs Y (CON LEGENDA)
    plt.subplot(2, 2, 3)
    plt.scatter(err_df['Err_X'], err_df['Err_Y'], alpha=0.2, c='purple', label='Bias Rilevato')
    plt.axhline(0, color='black', lw=1.5, linestyle='-', label='Asse Zero') 
    plt.axvline(0, color='black', lw=1.5, linestyle='-')
    plt.title('Bias di Accuratezza Planare (Err X vs Err Y)')
    plt.xlabel('Errore X [mm]')
    plt.ylabel('Errore Y [mm]')
    plt.legend(frameon=True, loc='best')

    # Grafico 4: Istogramma Errore Totale
    plt.subplot(2, 2, 4)
    sns.histplot(euclidean_error, kde=True, color='green')
    plt.title('Distribuzione Errore di Accuratezza (Modulo)')
    plt.xlabel('Errore [mm]')

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    analyze_relative_accuracy("out/results_pres_00.csv", "out/results_pres_50.csv")