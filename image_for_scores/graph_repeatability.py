import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

def analyze_repeatability(csv_path):
    # 1. Caricamento dati
    df = pd.read_csv(csv_path)
    
    # Filtriamo solo i frame dove entrambi sono stati trovati per un confronto equo
    df_clean = df[(df['charuco_found'] == 1) & (df['ico_found'] == 1)].copy()
    
    if df_clean.empty:
        print("Nessun dato valido trovato (controlla charuco_found e ico_found nel CSV).")
        return

    # 2. Definizione colonne
    charuco_cols = ['c_tx', 'c_ty', 'c_tz']
    ico_cols = ['i_tx', 'i_ty', 'i_tz']

    # 3. Calcolo Metriche Standard
    stats = pd.DataFrame({
        'Metric': ['Mean_X', 'Mean_Y', 'Mean_Z', 'Std_X', 'Std_Y', 'Std_Z', 'RMS_Precision'],
        'Charuco (mm)': [
            *df_clean[charuco_cols].mean(),
            *df_clean[charuco_cols].std(),
            np.sqrt(np.mean(np.sum(np.square(df_clean[charuco_cols] - df_clean[charuco_cols].mean()), axis=1)))
        ],
        'Icosaedro (mm)': [
            *df_clean[ico_cols].mean(),
            *df_clean[ico_cols].std(),
            np.sqrt(np.mean(np.sum(np.square(df_clean[ico_cols] - df_clean[ico_cols].mean()), axis=1)))
        ]
    })

    # Calcolo distanza relativa frame-per-frame (Drift tra i due sensori)
    relative_dist = np.linalg.norm(df_clean[charuco_cols].values - df_clean[ico_cols].values, axis=1)

    print("--- STATISTICHE DI RIPETIBILITÀ (CASO STAZIONARIO) ---")
    print(stats.round(4).to_string(index=False))
    print("-" * 50)
    print(f"Distanza media Charuco-Ico: {relative_dist.mean():.4f} mm")
    print(f"Deviazione Std Distanza:    {relative_dist.std():.4f} mm")

    # 4. Visualizzazione
    fig = plt.figure(figsize=(15, 12))
    sns.set_style("whitegrid")

    # --- GRAFICO 1: Dispersione XY (Precisione planare) ---
    plt.subplot(2, 2, 1)
    plt.scatter(df_clean['c_tx'], df_clean['c_ty'], alpha=0.5, label='Charuco', c='blue', s=20)
    plt.scatter(df_clean['i_tx'], df_clean['i_ty'], alpha=0.5, label='Icosaedro', c='red', s=20)
    plt.title('Dispersione Posizione (Piano XY)')
    plt.xlabel('X [mm]')
    plt.ylabel('Y [mm]')
    plt.legend()

    # --- GRAFICO 2: Boxplot Stabilità Z (Rumore di profondità) ---
    plt.subplot(2, 2, 2)
    z_data = pd.melt(df_clean[['c_tz', 'i_tz']], var_name='Metodo', value_name='Z_mm')
    sns.boxplot(data=z_data, x='Metodo', y='Z_mm', palette=['blue', 'red'])
    plt.title('Oscillazione Asse Z (Profondità)')

    # --- GRAFICO 3: Jitter Temporale (Distanza dal proprio centroide) ---
    plt.subplot(2, 2, 3)
    c_err = np.linalg.norm(df_clean[charuco_cols] - df_clean[charuco_cols].mean(), axis=1)
    i_err = np.linalg.norm(df_clean[ico_cols] - df_clean[ico_cols].mean(), axis=1)
    
    plt.plot(c_err, label='Charuco Jitter', color='blue', alpha=0.6)
    plt.plot(i_err, label='Icosaedro Jitter', color='red', alpha=0.6)
    plt.axhline(y=c_err.mean(), color='blue', linestyle='--', alpha=0.4)
    plt.axhline(y=i_err.mean(), color='red', linestyle='--', alpha=0.4)
    plt.title('Rumore di Posizionamento (Euclideo dal Centroide)')
    plt.ylabel('Errore [mm]')
    plt.xlabel('Frame Index')
    plt.legend()

    # --- GRAFICO 4: Stabilità della Distanza Relativa (Coerenza tra i due) ---
    plt.subplot(2, 2, 4)
    plt.plot(relative_dist, color='green', linewidth=1.5)
    plt.axhline(y=relative_dist.mean(), color='black', linestyle='--', label=f'Media: {relative_dist.mean():.2f}')
    plt.fill_between(range(len(relative_dist)), 
                     relative_dist.mean() - relative_dist.std(), 
                     relative_dist.mean() + relative_dist.std(), 
                     color='green', alpha=0.1, label='1-Sigma Zone')
    plt.title('Distanza Relativa Charuco-Ico (Drift)')
    plt.ylabel('Distanza [mm]')
    plt.xlabel('Frame Index')
    plt.legend()

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    # Assicurati che il file CSV sia nella stessa cartella o fornisci il percorso completo
    analyze_repeatability("results_repeatability_all.csv")