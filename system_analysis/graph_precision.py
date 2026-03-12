import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from mpl_toolkits.mplot3d import Axes3D

# Setup estetico coerente con l'analisi precedente
plt.style.use('seaborn-v0_8-muted')
COLORS = {'charuco': '#264653', 'ico': '#E76F51', 'accent': '#2A9D8F', 'grid': '#e0e0e0'}

def plot_dynamic_ate(df_valid):
    """Grafico 5: Absolute Trajectory Error (ATE) nel tempo"""
    error_3d = np.sqrt(
        (df_valid['c_tx'] - df_valid['i_tx'])**2 + 
        (df_valid['c_ty'] - df_valid['i_ty'])**2 + 
        (df_valid['c_tz'] - df_valid['i_tz'])**2
    )
    
    plt.figure(figsize=(12, 6), facecolor='white')
    plt.plot(error_3d, color=COLORS['ico'], linewidth=1.5, label='Errore Euclideo 3D')
    plt.fill_between(range(len(error_3d)), error_3d, color=COLORS['ico'], alpha=0.2)
    
    plt.axhline(error_3d.mean(), color='red', linestyle='--', label=f'Mean Error: {error_3d.mean():.3f} mm')
    
    plt.title('Errore di Inseguimento Dinamico (ATE)', fontsize=14, fontweight='bold')
    plt.xlabel('Frame ID', fontsize=12)
    plt.ylabel('Errore (mm)', fontsize=12)
    plt.legend()
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig('5_dynamic_ate.png', dpi=300)
    plt.show()

def plot_error_vs_depth(df_valid):
    """Grafico 6: Errore in funzione della distanza (Profondità Z)"""
    error_3d = np.sqrt((df_valid['c_tx'] - df_valid['i_tx'])**2 + (df_valid['c_ty'] - df_valid['i_ty'])**2 + (df_valid['c_tz'] - df_valid['i_tz'])**2)
    z_distance = df_valid['c_tz'] # Usiamo la Z del charuco come riferimento di distanza reale
    
    plt.figure(figsize=(10, 6), facecolor='white')
    sns.regplot(x=z_distance, y=error_3d, scatter_kws={'alpha':0.4, 'color':COLORS['accent']}, line_kws={'color':'red'})
    
    plt.title('Degradazione Accuratezza vs Distanza (Z)', fontsize=14, fontweight='bold')
    plt.xlabel('Distanza dalla Camera (Z in mm)', fontsize=12)
    plt.ylabel('Errore Euclideo 3D (mm)', fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.3)
    plt.tight_layout()
    plt.savefig('6_error_vs_z.png', dpi=300)
    plt.show()

def plot_velocity_comparison(df_valid):
    """Grafico 7: Confronto delle Velocità Istantanee (Lag e Fluidità)"""
    # Calcolo velocità come delta posizione tra frame consecutivi
    def calc_vel(tx, ty, tz):
        dt = 1 # Assumiamo frame costanti, altrimenti dividere per timestamp
        dx = np.diff(tx)
        dy = np.diff(ty)
        dz = np.diff(tz)
        return np.sqrt(dx**2 + dy**2 + dz**2) / dt

    v_charuco = calc_vel(df_valid['c_tx'], df_valid['c_ty'], df_valid['c_tz'])
    v_ico = calc_vel(df_valid['i_tx'], df_valid['i_ty'], df_valid['i_tz'])
    
    plt.figure(figsize=(12, 6), facecolor='white')
    plt.plot(v_charuco, label='Velocità Charuco (GT)', color=COLORS['charuco'], alpha=0.7)
    plt.plot(v_ico, label='Velocità Icosaedro', color=COLORS['ico'], alpha=0.8)
    
    plt.title('Profilo di Velocità: Fedeltà Dinamica', fontsize=14, fontweight='bold')
    plt.xlabel('Frame ID', fontsize=12)
    plt.ylabel('Velocità (mm/frame)', fontsize=12)
    plt.legend()
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig('7_velocity_profile.png', dpi=300)
    plt.show()

def plot_trajectory_3d(df_valid):
    """Grafico 8: Traiettoria 3D Comparativa"""
    fig = plt.figure(figsize=(12, 9), facecolor='white')
    ax = fig.add_subplot(111, projection='3d')
    
    ax.plot(df_valid['c_tx'], df_valid['c_ty'], df_valid['c_tz'], label='Percorso Charuco', color=COLORS['charuco'], linewidth=2)
    ax.plot(df_valid['i_tx'], df_valid['i_ty'], df_valid['i_tz'], label='Percorso Icosaedro', color=COLORS['ico'], linestyle='--', linewidth=2)
    
    # Marcatori di inizio e fine
    ax.scatter(df_valid['c_tx'].iloc[0], df_valid['c_ty'].iloc[0], df_valid['c_tz'].iloc[0], color='green', s=100, label='START')
    ax.scatter(df_valid['c_tx'].iloc[-1], df_valid['c_ty'].iloc[-1], df_valid['c_tz'].iloc[-1], color='red', s=100, label='END')

    ax.set_title('Ricostruzione Traiettoria 3D', fontsize=14, fontweight='bold')
    ax.set_xlabel('X (mm)')
    ax.set_ylabel('Y (mm)')
    ax.set_zlabel('Z (mm)')
    ax.legend()
    
    # Ottimizzazione vista
    ax.view_init(elev=20, azim=45)
    plt.tight_layout()
    plt.savefig('8_trajectory_3d.png', dpi=300)
    plt.show()

# --- ESECUZIONE ANALISI DINAMICA ---
def esegui_analisi_dinamica(path_csv):
    df = pd.read_csv(path_csv)
    df_valid = df[(df['charuco_found'] == 1) & (df['ico_found'] == 1)].copy()
    
    if len(df_valid) < 2:
        print("Dati insufficienti per l'analisi dinamica.")
        return
        
    plot_dynamic_ate(df_valid)
    plot_error_vs_depth(df_valid)
    plot_velocity_comparison(df_valid)
    plot_trajectory_3d(df_valid)

# Utilizzo:
esegui_analisi_dinamica('out/move_results_12_03_500.csv')