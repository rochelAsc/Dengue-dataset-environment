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
Investiga quais valores estão em con_classi / classi_fin por período.
"""

import pandas as pd
import pyarrow.parquet as pq
ARQ = BASE_DIR / "raw/dengue" / "sinan_dengue_2000_2025_harmonizado.parquet"

# Amostra de cada período, focando nos campos de classificação
cols_2000 = ["ano_arquivo", "con_classi", "con_criter", "con_evoluc"]
cols_2007 = ["ano_arquivo", "classi_fin", "criterio", "evolucao"]
cols_2014 = ["ano_arquivo", "classi_fin", "criterio", "evolucao"]

def amostrar(anos, colunas):
    pf = pq.ParquetFile(ARQ)
    acum = []
    for batch in pf.iter_batches(batch_size=200_000):
        df = batch.to_pandas()
        df = df[df["ano_arquivo"].isin(anos)]
        if len(df) > 0:
            acum.append(df)
        if sum(len(x) for x in acum) > 500_000:
            break
    if not acum:
        return pd.DataFrame()
    full = pd.concat(acum, ignore_index=True)
    cols_presentes = [c for c in colunas if c in full.columns]
    return full[cols_presentes]

print("=" * 70)
print("PERÍODO 2000-2006 (CON_CLASSI)")
print("=" * 70)
df1 = amostrar([2000, 2001, 2002], cols_2000)
print(f"Amostra: {len(df1):,} registros")
print(f"\nValores de con_classi:")
print(df1["con_classi"].value_counts(dropna=False).head(20).to_string())
print(f"\nValores de con_criter:")
print(df1["con_criter"].value_counts(dropna=False).head(10).to_string())
print(f"\nValores de con_evoluc:")
print(df1["con_evoluc"].value_counts(dropna=False).head(10).to_string())

print("\n" + "=" * 70)
print("PERÍODO 2007-2013 (CLASSI_FIN)")
print("=" * 70)
df2 = amostrar([2007, 2010, 2013], cols_2007)
print(f"Amostra: {len(df2):,} registros")
print(f"\nValores de classi_fin:")
print(df2["classi_fin"].value_counts(dropna=False).head(20).to_string())
print(f"\nValores de criterio:")
print(df2["criterio"].value_counts(dropna=False).head(10).to_string())

print("\n" + "=" * 70)
print("PERÍODO 2014+ (CLASSI_FIN)")
print("=" * 70)
df3 = amostrar([2015, 2019, 2024], cols_2014)
print(f"Amostra: {len(df3):,} registros")
print(f"\nValores de classi_fin:")
print(df3["classi_fin"].value_counts(dropna=False).head(20).to_string())
print(f"\nValores de criterio:")
print(df3["criterio"].value_counts(dropna=False).head(10).to_string())