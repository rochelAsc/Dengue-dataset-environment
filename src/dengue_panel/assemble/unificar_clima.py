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
Unifica BR-DWGD (2000-2020) + NASA original + NASA retry.
"""

import pandas as pd
import numpy as np
DIR_CLIMA = BASE_DIR / "raw/climate" / "parquets"

br = pd.read_parquet(DIR_CLIMA / "dados_clima_brdwgd_diario.parquet")
br["date"] = pd.to_datetime(br["date"])

nasa_orig = pd.read_parquet(DIR_CLIMA / "dados_clima_nasa_diario.parquet")
nasa_orig["date"] = pd.to_datetime(nasa_orig["date"])

nasa_retry = pd.read_parquet(DIR_CLIMA / "dados_clima_nasa_retry.parquet")
nasa_retry["date"] = pd.to_datetime(nasa_retry["date"])

# Junta os dois NASA (não devem ter overlap — retry só baixou os faltantes)
nasa = pd.concat([nasa_orig, nasa_retry], ignore_index=True)
nasa = nasa.drop_duplicates(["cod_mun", "date"]).sort_values(["cod_mun", "date"])

cols = ["cod_mun", "date", "tmax", "tmin", "pr", "rh", "eto", "rs"]
br, nasa = br[cols], nasa[cols]

corte = pd.Timestamp("2020-08-01")
unificado = pd.concat([br[br["date"] < corte], nasa[nasa["date"] >= corte]])
unificado = unificado.sort_values(["cod_mun", "date"]).reset_index(drop=True)

print(f"Total: {len(unificado):,}")
print(f"Municípios: {unificado['cod_mun'].nunique():,}")
print(f"Período: {unificado['date'].min().date()} a {unificado['date'].max().date()}")

# Verifica cobertura pós-2020 por município
pos = unificado[unificado["date"] >= corte]
muns_pos = pos.groupby("cod_mun").size()
print(f"\nMunicípios com dados pós-2020: {len(muns_pos):,}")
print(f"Municípios sem dados pós-2020: {5571 - len(muns_pos):,}")
print(f"Dias por município (pós-2020): min={muns_pos.min()}, "
      f"mediana={muns_pos.median()}, max={muns_pos.max()}")

unificado.to_parquet(DIR_CLIMA / "dados_clima_diario_unificado.parquet",
                     index=False, compression="snappy")
print(f"\n✓ Salvo")