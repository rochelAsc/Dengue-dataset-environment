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
Baixa dados diários do NASA POWER para todos os municípios brasileiros.
Período: 2020-08-01 a 2025-12-31 (preenche a lacuna do BR-DWGD).
"""

import io
import time
import requests
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

DIR_SAIDA = BASE_DIR / "raw/climate" / "parquets"
DIR_SAIDA.mkdir(exist_ok=True, parents=True)

ARQ_SAIDA = DIR_SAIDA / "dados_clima_nasa_diario.parquet"
ARQ_COORDS = DIR_SAIDA / "municipios_coords.csv"

URL_COORDS = (
    "https://raw.githubusercontent.com/kelvins/"
    "Municipios-Brasileiros/main/csv/municipios.csv"
)
URL_API = "https://power.larc.nasa.gov/api/temporal/daily/point"

START = "20200801"
END = "20251231"
PARAMS = "PRECTOTCORR,T2M_MAX,T2M_MIN,RH2M,ALLSKY_SFC_SW_DWN"
COMMUNITY = "AG"  # Agroclimatology

MAX_WORKERS = 10
RETRY = 3
TIMEOUT = 60

def obter_coordenadas():
    """Baixa lat/lon dos municípios brasileiros."""
    if ARQ_COORDS.exists():
        print(f"✓ Coordenadas em cache: {ARQ_COORDS.name}")
        return pd.read_csv(ARQ_COORDS, dtype={"cod_mun": str})

    print("Baixando coordenadas dos municípios...")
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
    coords.to_csv(ARQ_COORDS, index=False)
    print(f"  ✓ {len(coords):,} municípios com coordenadas")
    return coords

def baixar_municipio(cod_mun, lat, lon):
    """Faz a requisição para um município e retorna DataFrame longo."""
    params = {
        "parameters": PARAMS,
        "community": COMMUNITY,
        "longitude": lon,
        "latitude": lat,
        "start": START,
        "end": END,
        "format": "JSON",
    }

    for tentativa in range(1, RETRY + 1):
        try:
            resp = requests.get(URL_API, params=params, timeout=TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            break
        except Exception:
            if tentativa == RETRY:
                return None
            time.sleep(2 ** tentativa)

    try:
        parametros = data["properties"]["parameter"]
    except (KeyError, TypeError):
        return None

    # Constrói DataFrame a partir dos dicionários {YYYYMMDD: valor}
    df = pd.DataFrame(parametros)
    df.index.name = "date_str"
    df = df.reset_index()

    df["date"] = pd.to_datetime(df["date_str"], format="%Y%m%d", errors="coerce")
    df = df.dropna(subset=["date"])

    # Substitui sentinelas (-999) por NaN
    for col in df.columns:
        if col not in ["date_str", "date"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].replace(-999.0, np.nan)
            df[col] = df[col].replace(-999, np.nan)

    # Renomeia para o esquema do pipeline
    df = df.rename(columns={
        "PRECTOTCORR": "pr",
        "T2M_MAX": "tmax",
        "T2M_MIN": "tmin",
        "RH2M": "rh",
        "ALLSKY_SFC_SW_DWN": "rs",
    })

    # Colunas ausentes no NASA POWER: eto (deixa NaN para compatibilidade)
    df["eto"] = np.nan

    df["cod_mun"] = cod_mun
    return df[["cod_mun", "date", "tmax", "tmin", "pr", "rh", "eto", "rs"]]

def main():
    coords = obter_coordenadas()
    print(f"\nBaixando NASA POWER para {len(coords):,} municípios")
    print(f"  Período: {START} a {END}")
    print(f"  Workers: {MAX_WORKERS}\n")

    tarefas = list(zip(coords["cod_mun"], coords["lat"], coords["lon"]))
    frames = []
    falhas = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(baixar_municipio, cod, lat, lon): cod
            for cod, lat, lon in tarefas
        }

        for future in tqdm(as_completed(futures), total=len(futures), desc="Municípios"):
            cod = futures[future]
            try:
                df = future.result()
                if df is not None and len(df) > 0:
                    frames.append(df)
                else:
                    falhas.append(cod)
            except Exception:
                falhas.append(cod)

    if not frames:
        print("❌ Nenhum dado foi baixado.")
        return

    print(f"\nConsolidando {len(frames):,} municípios...")
    base = pd.concat(frames, ignore_index=True, sort=False)
    base = base.sort_values(["cod_mun", "date"]).reset_index(drop=True)

    print(f"\n=== VALIDAÇÃO ===")
    print(f"Registros: {len(base):,}")
    print(f"Municípios: {base['cod_mun'].nunique():,}")
    print(f"Período: {base['date'].min().date()} a {base['date'].max().date()}")
    print(f"Falhas: {len(falhas):,}")
    if falhas:
        print(f"  Primeiros 10: {falhas[:10]}")

    for col in ["tmax", "tmin", "pr", "rh", "rs"]:
        n_nan = base[col].isna().sum()
        print(f"  {col}: {n_nan:,} NaN ({n_nan/len(base)*100:.2f}%)")

    print(f"\nSalvando em {ARQ_SAIDA.name} ...")
    base.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"  ✓ {len(base):,} registros | {ARQ_SAIDA.stat().st_size / 1024**2:.1f} MB")

if __name__ == "__main__":
    main()