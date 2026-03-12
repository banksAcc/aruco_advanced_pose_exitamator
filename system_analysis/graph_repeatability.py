import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# Impostiamo uno stile moderno
plt.style.use('seaborn-v0_8-muted') 
COLORS = {
    'charuco': '#264653', 
    'ico': '#E76F51', 
    'accent': '#2A9D8F', 
    'grid': '#e0e0e0',
    'charuco_alt': '#1D3557'
}

# --- FUNZIONI PER IL SOLO CHARUCO (REFERENCE) ---

def plot_charuco_jitter(df_valid):
    """Grafico 1b: Jitter Assiale Solo Charuco"""
    # Rumore intrinseco del riferimento rispetto alla sua media
    j_x = df_valid['c_tx'] - df_valid['c_tx'].mean()
    j_y = df_valid['c_ty'] - df_valid['c_ty'].mean()
    j_z = df_valid['c_tz'] - df_valid['c_tz'].mean()
    
    plt.figure(figsize=(10, 7), facecolor='white')
    bplot = plt.boxplot([j_x, j_y, j_z], 
                        labels=['Asse X', 'Asse Y', 'Asse Z'], 
                        patch_artist=True,
                        medianprops=dict(color='white', linewidth=1.5))
    
    for patch in bplot['boxes']:
        patch.set_facecolor(COLORS['charuco'])
        patch.set_alpha(0.8)

    plt.title('Rumore Intrinseco Charuco (Ground Truth Jitter)', fontsize=14, fontweight='bold')
    plt.ylabel('Deviazione dalla media (mm)', fontsize=12)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig('1b_charuco_jitter.png', dpi=300)
    plt.show()

def plot_charuco_drift(df_valid):
    """Grafico 2b: Drift Temporale Solo Charuco"""
    d_x = df_valid['c_tx'] - df_valid['c_tx'].iloc[0]
    d_y = df_valid['c_ty'] - df_valid['c_ty'].iloc[0]
    d_z = df_valid['c_tz'] - df_valid['c_tz'].iloc[0]
    
    plt.figure(figsize=(12, 6), facecolor='white')
    plt.plot(d_x, label='Drift X', color='#457B9D', alpha=0.8)
    plt.plot(d_y, label='Drift Y', color='#1D3557', alpha=0.8)
    plt.plot(d_z, label='Drift Z', color='#A8DADC', linewidth=2)
    
    plt.title('Stabilità Temporale Charuco (Reference Drift)', fontsize=14, fontweight='bold')
    plt.xlabel('Frame ID', fontsize=12)
    plt.ylabel('Variazione Posizione (mm)', fontsize=12)
    plt.legend()
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig('2b_charuco_drift.png', dpi=300)
    plt.show()

def plot_charuco_noise_dist(df_valid):
    """Grafico 4b: Distribuzione Rumore Statistico Charuco"""
    # Distanza euclidea di ogni punto del charuco dalla sua stessa media
    noise_3d = np.sqrt(
        (df_valid['c_tx'] - df_valid['c_tx'].mean())**2 + 
        (df_valid['c_ty'] - df_valid['c_ty'].mean())**2 + 
        (df_valid['c_tz'] - df_valid['c_tz'].mean())**2
    )
    
    plt.figure(figsize=(10, 6), facecolor='white')
    sns.histplot(noise_3d, kde=True, color=COLORS['charuco'], bins=25, alpha=0.6)
    
    plt.axvline(noise_3d.mean(), color='red', linestyle='--', label=f'Noise Floor Medio: {noise_3d.mean():.4f} mm')
    
    plt.title('Noise Floor del Sistema (Solo Charuco)', fontsize=14, fontweight='bold')
    plt.xlabel('Deviazione Euclidea 3D dalla Media (mm)', fontsize=12)
    plt.ylabel('Frequenza', fontsize=12)
    plt.legend()
    plt.grid(axis='y', linestyle='--', alpha=0.3)
    plt.tight_layout()
    plt.savefig('4b_charuco_noise_dist.png', dpi=300)
    plt.show()

# --- FUNZIONI ORIGINALI (ICO + CONFRONTO) ---

def plot_jitter_axial(df_valid):
    jitter_x = df_valid['i_tx'] - df_valid['i_tx'].mean()
    jitter_y = df_valid['i_ty'] - df_valid['i_ty'].mean()
    jitter_z = df_valid['i_tz'] - df_valid['i_tz'].mean()
    plt.figure(figsize=(10, 7), facecolor='white')
    bplot = plt.boxplot([jitter_x, jitter_y, jitter_z], labels=['X', 'Y', 'Z'], patch_artist=True)
    for patch in bplot['boxes']: patch.set_facecolor(COLORS['ico']); patch.set_alpha(0.7)
    plt.title('Jitter Assiale Icosaedro', fontsize=14, fontweight='bold'); plt.ylabel('mm')
    plt.grid(axis='y', linestyle='--'); plt.tight_layout()
    plt.savefig('1_jitter_assiale_ico.png', dpi=300); plt.show()

def plot_temporal_drift(df_valid):
    plt.figure(figsize=(12, 6), facecolor='white')
    plt.plot(df_valid['i_tx'] - df_valid['i_tx'].iloc[0], label='X', color='#264653')
    plt.plot(df_valid['i_ty'] - df_valid['i_ty'].iloc[0], label='Y', color='#2A9D8F')
    plt.plot(df_valid['i_tz'] - df_valid['i_tz'].iloc[0], label='Z', color='#E76F51', linewidth=2)
    plt.title('Drift Temporale Icosaedro', fontsize=14, fontweight='bold'); plt.legend()
    plt.grid(True, linestyle=':'); plt.tight_layout()
    plt.savefig('2_drift_temporale_ico.png', dpi=300); plt.show()

def plot_cloud_spread(df_valid):
    plt.figure(figsize=(9, 8), facecolor='white')
    plt.scatter(df_valid['i_tx'], df_valid['i_ty'], color=COLORS['ico'], alpha=0.4, s=20, label='Icosaedro')
    plt.scatter(df_valid['c_tx'], df_valid['c_ty'], color=COLORS['charuco'], alpha=0.3, s=20, label='Charuco')
    plt.title('Confronto Dispersione Spaziale XY', fontsize=14, fontweight='bold')
    plt.axis('equal'); plt.legend(); plt.grid(True, linestyle='--'); plt.tight_layout()
    plt.savefig('3_cloud_spread_comparison.png', dpi=300); plt.show()

def plot_error_distribution(df_valid):
    error_3d = np.sqrt((df_valid['c_tx']-df_valid['i_tx'])**2 + (df_valid['c_ty']-df_valid['i_ty'])**2 + (df_valid['c_tz']-df_valid['i_tz'])**2)
    plt.figure(figsize=(10, 6), facecolor='white')
    sns.histplot(error_3d, kde=True, color=COLORS['accent'], bins=25, alpha=0.6)
    plt.axvline(error_3d.mean(), color='red', linestyle='--', label=f'Media: {error_3d.mean():.3f} mm')
    plt.title('Distribuzione Errore Euclideo (Ico vs Charuco)', fontsize=14, fontweight='bold')
    plt.legend(); plt.grid(axis='y', linestyle='--'); plt.tight_layout()
    plt.savefig('4_distribuzione_errore.png', dpi=300); plt.show()

# --- ESECUZIONE ---

def esegui_analisi_completa(path_csv):
    df = pd.read_csv(path_csv)
    df_valid = df[(df['charuco_found'] == 1) & (df['ico_found'] == 1)].copy()
    
    if df_valid.empty:
        print("Dati insufficienti.")
        return
        
    # Grafici Icosaedro / Confronto
    plot_jitter_axial(df_valid)
    plot_temporal_drift(df_valid)
    plot_cloud_spread(df_valid)
    plot_error_distribution(df_valid)

    # Grafici Solo Charuco (Reference)
    print("Generazione grafici di riferimento (Charuco)...")
    plot_charuco_jitter(df_valid)
    plot_charuco_drift(df_valid)
    plot_charuco_noise_dist(df_valid)

esegui_analisi_completa('results_12_03_400.csv')