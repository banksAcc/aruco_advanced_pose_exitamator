import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

def analyze_relative_accuracy(path_folder_a, path_folder_b):
    # 1. Caricamento dei due dataset (Stazione A e Stazione B)
    df_a = pd.read_csv(path_folder_a)
    df_b = pd.read_csv(path_folder_b)

    # Allineamento dei frame: prendiamo solo i frame presenti e validi in entrambi i file
    # Questo garantisce che stiamo confrontando lo STESSO istante temporale/frame
    common_idx = df_a.index.intersection(df_b.index)
    df_a = df_a.loc[common_idx]
    df_b = df_b.loc[common_idx]

    # Filtro: Entrambi i sistemi devono aver visto i target in entrambi i path
    mask = (df_a['charuco_found'] == 1) & (df_a['ico_found'] == 1) & \
           (df_b['charuco_found'] == 1) & (df_b['ico_found'] == 1)
    
    df_a_clean = df_a[mask].copy()
    df_b_clean = df_b[mask].copy()

    if df_a_clean.empty:
        print("Errore: Nessun frame coincidente trovato con tutti i target visibili.")
        return

    # 2. Definizione coordinate
    c_cols = ['c_tx', 'c_ty', 'c_tz']
    i_cols = ['i_tx', 'i_ty', 'i_tz']

    # 3. Calcolo dello SPOSTAMENTO misurato da ciascun sistema (Frame-per-Frame)
    delta_charuco = df_b_clean[c_cols].values - df_a_clean[c_cols].values
    delta_ico = df_b_clean[i_cols].values - df_a_clean[i_cols].values

    # 4. Calcolo dell'ERRORE dell'Icosaedro rispetto alla ChAruco (Ground Truth)
    # L'errore è la differenza tra i due vettori spostamento
    error_vectors = delta_ico - delta_charuco
    
    # Magnitudo dell'errore (Errore Euclideo 3D)
    euclidean_error = np.linalg.norm(error_vectors, axis=1)

    # 5. Creazione DataFrame Risultati per Plotting
    err_df = pd.DataFrame(error_vectors, columns=['Err_X', 'Err_Y', 'Err_Z'])
    err_df['Euclidean_Err'] = euclidean_error

    # --- STATISTICHE ---
    print("--- ANALISI ACCURATEZZA: ICOSAEDRO vs CHARUCO (GT) ---")
    print(err_df.describe().loc[['mean', 'std', 'min', 'max']])
    
    # --- VISUALIZZAZIONE ---
    fig = plt.figure(figsize=(16, 10))
    sns.set_style("whitegrid")

    # Grafico 1: Distribuzione Errore per Asse
    plt.subplot(2, 2, 1)
    sns.boxplot(data=err_df[['Err_X', 'Err_Y', 'Err_Z']], palette="Set2")
    plt.title('Discrepanza Spostamento per Asse (Ico - ChAruco)')
    plt.ylabel('Errore [mm]')

    # Grafico 2: Errore Euclideo nel tempo (stabilità dell'accuratezza)
    plt.subplot(2, 2, 2)
    plt.plot(euclidean_error, color='red', alpha=0.7, label='Errore 3D')
    plt.axhline(y=euclidean_error.mean(), color='black', linestyle='--', label=f'Mean: {euclidean_error.mean():.3f}')
    plt.title('Errore Euclideo Totale dello Spostamento')
    plt.xlabel('Frame ID')
    plt.ylabel('Errore [mm]')
    plt.legend()

    # Grafico 3: Scatter Plot Errore X vs Y
    plt.subplot(2, 2, 3)
    plt.scatter(err_df['Err_X'], err_df['Err_Y'], alpha=0.5, c='purple')
    plt.axhline(0, color='black', lw=1); plt.axvline(0, color='black', lw=1)
    plt.title('Bias di Accuratezza Planare (Err X vs Err Y)')
    plt.xlabel('Errore X [mm]')
    plt.ylabel('Errore Y [mm]')

    # Grafico 4: Istogramma Errore Totale
    plt.subplot(2, 2, 4)
    sns.histplot(euclidean_error, kde=True, color='green')
    plt.title('Distribuzione Errore di Accuratezza (Modulo)')
    plt.xlabel('Errore [mm]')

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    # Path dei CSV generati dalle due diverse posizioni del sistema
    analyze_relative_accuracy("out/results_pres_00.csv", "out/results_pres_50.csv")