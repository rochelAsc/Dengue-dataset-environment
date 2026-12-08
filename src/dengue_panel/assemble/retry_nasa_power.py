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
Retry NASA POWER com rate limiting.
- Reutiliza os 712 já baixados
- Busca apenas os faltantes com ~20 req/min (seguro)
- Salva progresso a cada 50 municípios
"""

import time
import requests
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

DIR_SAIDA = BASE_DIR / "raw/climate" / "parquets"

ARQ_EXISTENTE = DIR_SAIDA / "dados_clima_nasa_diario.parquet"
ARQ_COORDS = DIR_SAIDA / "municipios_coords.csv"
ARQ_PROGRESSO = DIR_SAIDA / "nasa_retry_progresso.txt"
ARQ_RETRY = DIR_SAIDA / "dados_clima_nasa_retry.parquet"

URL_API = "https://power.larc.nasa.gov/api/temporal/daily/point"
START = "20200801"
END = "20251231"
PARAMS = "PRECTOTCORR,T2M_MAX,T2M_MIN,RH2M,ALLSKY_SFC_SW_DWN"
COMMUNITY = "AG"

WORKERS = 4         # 4 workers
SLEEP_PER_WORKER = 8  # 8s entre requisições → 4 × 60/8 = 30 req/min, com margem
RETRY = 5
TIMEOUT = 180

def baixar_municipio(cod_mun, lat, lon):
    """Baixa um município com rate limiting e backoff."""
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
            time.sleep(SLEEP_PER_WORKER)  # rate limiting
            resp = requests.get(URL_API, params=params, timeout=TIMEOUT)

            if resp.status_code == 429:
                print(f"  ⚠ 429 em {cod_mun}, dormindo 90s (tentativa {tentativa})")
                time.sleep(90)
                continue

            resp.raise_for_status()
            data = resp.json()

            parametros = data["properties"]["parameter"]
            df = pd.DataFrame(parametros)
            df.index.name = "date_str"
            df = df.reset_index()
            df["date"] = pd.to_datetime(df["date_str"], format="%Y%m%d", errors="coerce")
            df = df.dropna(subset=["date"])

            for col in df.columns:
                if col not in ["date_str", "date"]:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
                    df[col] = df[col].replace(-999.0, np.nan).replace(-999, np.nan)

            df = df.rename(columns={
                "PRECTOTCORR": "pr",
                "T2M_MAX": "tmax",
                "T2M_MIN": "tmin",
                "RH2M": "rh",
                "ALLSKY_SFC_SW_DWN": "rs",
            })
            df["eto"] = np.nan
            df["cod_mun"] = cod_mun

            return df[["cod_mun", "date", "tmax", "tmin", "pr", "rh", "eto", "rs"]]
        except Exception as e:
            if tentativa == RETRY:
                return None
            time.sleep(2 ** tentativa)

    return None

def main():
    # Identifica faltantes
    print("Identificando municípios faltantes...")
    existente = pd.read_parquet(ARQ_EXISTENTE, columns=["cod_mun"])
    ja_baixados = set(existente["cod_mun"].unique())
    print(f"  Já baixados: {len(ja_baixados):,}")

    coords = pd.read_csv(ARQ_COORDS, dtype={"cod_mun": str})
    faltantes = coords[~coords["cod_mun"].isin(ja_baixados)].copy()
    print(f"  Faltantes: {len(faltantes):,}")

    # Retomada: pula os já feitos no retry
    if ARQ_PROGRESSO.exists():
        processados = set(ARQ_PROGRESSO.read_text().splitlines())
        faltantes = faltantes[~faltantes["cod_mun"].isin(processados)]
        print(f"  Após retomada: {len(faltantes):,}")

    if len(faltantes) == 0:
        print("Todos já processados.")
        return

    # Estimativa
    throughput = WORKERS / (SLEEP_PER_WORKER + 6)  # ~6s latência + sleep
    min_estimado = len(faltantes) / throughput / 60
    print(f"\nEstimativa: {throughput*60:.1f} req/min → {min_estimado:.0f} minutos "
          f"(~{min_estimado/60:.1f}h)")

    # Executa
    print(f"\nBaixando com {WORKERS} workers, {SLEEP_PER_WORKER}s entre requisições...")
    tarefas = list(zip(faltantes["cod_mun"], faltantes["lat"], faltantes["lon"]))
    frames_retry = []
    falhas = []

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = {
            executor.submit(baixar_municipio, cod, lat, lon): cod
            for cod, lat, lon in tarefas
        }

        for i, future in enumerate(tqdm(as_completed(futures), total=len(futures), desc="Retry"), 1):
            cod = futures[future]
            try:
                df = future.result()
                if df is not None and len(df) > 0:
                    frames_retry.append(df)
                else:
                    falhas.append(cod)
            except Exception:
                falhas.append(cod)

            # Progresso + checkpoint a cada 50
            with open(ARQ_PROGRESSO, "a") as f:
                f.write(f"{cod}\n")

            if i % 50 == 0:
                if frames_retry:
                    pd.concat(frames_retry, ignore_index=True).to_parquet(
                        ARQ_RETRY, index=False, compression="snappy"
                    )
                print(f"  [{i}/{len(futures)}] checkpoint | "
                      f"sucessos={len(frames_retry)} falhas={len(falhas)}")

    # Salva final
    if frames_retry:
        retry = pd.concat(frames_retry, ignore_index=True)
        retry.to_parquet(ARQ_RETRY, index=False, compression="snappy")
        print(f"\n✓ {len(retry):,} registros de {retry['cod_mun'].nunique():,} municípios")
        print(f"  Salvo: {ARQ_RETRY.name}")
    print(f"\nFalhas finais: {len(falhas):,}")
    if falhas:
        print(f"  Primeiros 20: {falhas[:20]}")

if __name__ == "__main__":
    main()