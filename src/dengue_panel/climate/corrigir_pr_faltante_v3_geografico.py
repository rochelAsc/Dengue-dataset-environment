from __future__ import annotations

import sys
from pathlib import Path

# Allow `python path/to/script.py` without prior editable install.
_SRC = Path(__file__).resolve().parents[2]
if (_SRC / "dengue_panel").is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from dengue_panel.paths import (
    DATA_DIR as BASE_DIR,
    PRINCIPAL,
    RAW_CLIMATE,
    RAW_DENGUE,
    RAW_POPULATION,
    RAW_SOCIO,
)

"""
Corrige pr faltante usando o VIZINHO GEOGRÁFICO REAL (distância haversine).
Fonte das coordenadas: github.com/kelvins/Municipios-Brasileiros
"""

import gc
import io
import requests
import numpy as np
import pandas as pd
ARQ_DIARIO = BASE_DIR / 'raw' / 'climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'
BACKUP = ARQ_DIARIO.with_suffix(".parquet.bak2")
URL_COORDS = (
    "https://raw.githubusercontent.com/kelvins/"
    "Municipios-Brasileiros/main/csv/municipios.csv"
)

pd.set_option("display.width", 220)

def haversine(lat1, lon1, lat2, lon2):
    """Distância em km entre dois pontos geográficos."""
    R = 6371.0
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlam = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2)**2
    return 2 * R * np.arcsin(np.sqrt(a))

def carregar_coordenadas():
    print(f"Baixando coordenadas de municípios: {URL_COORDS.split('/')[-1]} ...")
    resp = requests.get(URL_COORDS, timeout=60)
    resp.raise_for_status()
    coords = pd.read_csv(io.StringIO(resp.text))
    coords = coords.rename(columns={
        "codigo_ibge": "cod_mun",
        "latitude": "lat",
        "longitude": "lon",
    })
    coords["cod_mun"] = coords["cod_mun"].astype(str).str.zfill(7)
    coords = coords[["cod_mun", "lat", "lon"]].drop_duplicates("cod_mun")
    print(f"  {len(coords):,} municípios com coordenadas")
    return coords

def identificar_municipios_sem_pr(df):
    prop_nan = df.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    return sorted(prop_nan[prop_nan == 1.0].index.tolist())

def main():
    print("Restaurando do backup .bak2 ...")
    if not BACKUP.exists():
        print(f"✗ Backup não encontrado: {BACKUP}")
        return
    df = pd.read_parquet(BACKUP)
    df["date"] = pd.to_datetime(df["date"])
    print(f"  {len(df):,} registros | {df['cod_mun'].nunique()} municípios")

    # Coordenadas
    coords = carregar_coordenadas()
    coords_idx = coords.set_index("cod_mun")

    # Faltantes
    faltantes = identificar_municipios_sem_pr(df)
    print(f"\nMunicípios com pr 100% NaN: {len(faltantes)}")

    # Municípios com pr válido (candidatos a doadores)
    validos = df.dropna(subset=["pr"])["cod_mun"].unique()
    validos = [c for c in validos if c in coords_idx.index]
    print(f"Candidatos a doadores (com pr válido e coordenada): {len(validos):,}")

    # Encontra o vizinho geográfico mais próximo de cada faltante
    print("\nCalculando vizinhos geográficos reais...")
    mapa_vizinhos = {}
    for cod in faltantes:
        if cod not in coords_idx.index:
            print(f"  ⚠ {cod}: sem coordenada")
            continue
        lat0 = coords_idx.loc[cod, "lat"]
        lon0 = coords_idx.loc[cod, "lon"]

        # Distância a todos os candidatos da mesma UF
        uf = cod[:2]
        candidatos_uf = [c for c in validos if c.startswith(uf)]
        if not candidatos_uf:
            # Se não houver na mesma UF, aceita qualquer UF
            candidatos_uf = validos

        lats = coords_idx.loc[candidatos_uf, "lat"].values
        lons = coords_idx.loc[candidatos_uf, "lon"].values
        dists = haversine(lat0, lon0, lats, lons)
        idx_min = int(np.argmin(dists))
        vizinho = candidatos_uf[idx_min]
        dist_km = dists[idx_min]
        mapa_vizinhos[cod] = vizinho
        print(f"  {cod} ← {vizinho} ({dist_km:.1f} km)")

    # Salva o mapa para documentação do artigo
    pd.DataFrame([
        {"cod_faltante": k, "cod_vizinho": v}
        for k, v in mapa_vizinhos.items()
    ]).to_csv(
        ARQ_DIARIO.parent / "mapa_imputacao_pr.csv",
        index=False,
    )
    print(f"\n  ✓ Mapa salvo em mapa_imputacao_pr.csv")

    # Aplica imputação preservando as demais colunas
    print("\nPreenchendo apenas a coluna pr ...")
    df = df.set_index(["cod_mun", "date"]).sort_index()

    for cod, vizinho in mapa_vizinhos.items():
        try:
            pr_vizinho = df.loc[vizinho, "pr"]
            # Alinha por data
            pr_alinhado = pr_vizinho.reindex(df.loc[cod].index)
            df.loc[cod, "pr"] = pr_alinhado.values
        except Exception as e:
            print(f"  ✗ {cod}: {e}")

    df = df.reset_index().sort_values(["cod_mun", "date"]).reset_index(drop=True)

    # Validação
    print(f"\n=== VALIDAÇÃO FINAL ===")
    print(f"Registros: {len(df):,}")
    print(f"Municípios: {df['cod_mun'].nunique()}")
    prop_nan = df.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    print(f"Municípios com pr 100% NaN: {(prop_nan == 1.0).sum()}")
    print(f"Municípios com pr > 0% NaN: {(prop_nan > 0).sum()}")

    for col in ["tmax", "tmin", "rh", "eto", "rs"]:
        n_nan = df[col].isna().sum()
        print(f"  {col}: {n_nan:,} NaN ({n_nan/len(df)*100:.3f}%)")

    # Amostra 1100015
    print("\n1100015 em jan/2000:")
    sub = df[(df["cod_mun"] == "1100015") &
             (df["date"] >= "2000-01-01") &
             (df["date"] <= "2000-01-07")]
    print(sub[["date", "tmax", "tmin", "pr", "rh", "eto", "rs"]].to_string(index=False))

    # Salva
    print(f"\nSalvando em {ARQ_DIARIO.name} ...")
    df.to_parquet(ARQ_DIARIO, index=False, compression="snappy")
    print(f"  ✓ {len(df):,} registros | "
          f"{ARQ_DIARIO.stat().st_size / 1024**2:.1f} MB")

if __name__ == "__main__":
    main()