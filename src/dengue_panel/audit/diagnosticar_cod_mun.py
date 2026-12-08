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
Diagnóstico dos dois problemas: cod_mun inválido e SEM_NOT malformado.
"""

import pandas as pd
import requests
ARQ_SINAN = BASE_DIR / "raw/dengue" / "sinan_dengue_2000_2025_harmonizado.parquet"
ARQ_AGG = BASE_DIR / "interim" / "sinan_semanal_agregado.parquet"

# ─── 1. Lista oficial de municípios do IBGE ───
print("Baixando lista oficial de municípios do IBGE...")
resp = requests.get(
    "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
    timeout=120,
)
muns_oficiais = {str(m["id"]).zfill(7) for m in resp.json()}
print(f"  {len(muns_oficiais):,} municípios oficiais")

# ─── 2. Diagnóstico do cache ───
print("\n" + "=" * 60)
print("DIAGNÓSTICO DO CACHE")
print("=" * 60)
agg = pd.read_parquet(ARQ_AGG)
muns_cache = set(agg["cod_mun"].unique())
print(f"Municípios no cache: {len(muns_cache):,}")
invalidos = muns_cache - muns_oficiais
print(f"Municípios inválidos (não no IBGE): {len(invalidos):,}")
print(f"Municípios válidos: {len(muns_cache & muns_oficiais):,}")

print(f"\nDistribuição de tamanho de cod_mun inválido:")
invalidos_series = pd.Series(list(invalidos))
print(invalidos_series.str.len().value_counts().to_string())

print(f"\nPrimeiros 20 códigos inválidos:")
print(sorted(list(invalidos))[:20])

# Quantos registros/casos estão em municípios inválidos?
mask_inv = agg["cod_mun"].isin(invalidos)
print(f"\nRegistros em municípios inválidos: {mask_inv.sum():,} "
      f"({mask_inv.mean()*100:.2f}%)")
print(f"Casos confirmados em municípios inválidos: "
      f"{agg.loc[mask_inv, 'casos_confirmados'].sum():,}")

# ─── 3. Amostra dos registros removidos (SEM_NOT malformado) ───
print("\n" + "=" * 60)
print("INVESTIGAÇÃO DOS REGISTROS REMOVIDOS (SEM_NOT malformado)")
print("=" * 60)

cols = ["cod_mun", "sem_not", "ano_epi", "sem_epi", "classificacao_final"]
df = pd.read_parquet(ARQ_SINAN, columns=cols)

mask_inv_ano = (
    df["ano_epi"].isna() |
    (df["ano_epi"] < 1999) |
    (df["ano_epi"] > 2030)
)
amostra = df[mask_inv_ano].head(30)
print(f"Total com ano_epi inválido: {mask_inv_ano.sum():,}")
print(f"\nAmostra de 30 registros:")
print(amostra.to_string(index=False))

print(f"\nDistribuição de classificacao_final nos removidos:")
print(df.loc[mask_inv_ano, "classificacao_final"].value_counts().to_string())

print(f"\nDistribuição de SEM_NOT (top 10 strings únicas):")
print(df.loc[mask_inv_ano, "sem_not"].astype(str).value_counts().head(10).to_string())

# ─── 4. Análise: dá para recuperar? ───
print("\n" + "=" * 60)
print("É POSSÍVEL RECUPERAR OS REGISTROS?")
print("=" * 60)
sem_limpo = (
    df.loc[mask_inv_ano, "sem_not"]
    .astype(str).str.strip().str.replace(r"\D", "", regex=True)
)
print(f"Tamanho da string após limpeza:")
print(sem_limpo.str.len().value_counts().to_string())

# Se o tamanho for 4, é YYWW — dá para recuperar
mask_4 = sem_limpo.str.len() == 4
if mask_4.any():
    print(f"\n{mask_4.sum():,} registros têm SEM_NOT de 4 dígitos (formato YYWW)")
    print("Exemplos:")
    for s in sem_limpo[mask_4].head(10).tolist():
        yy, ww = s[:2], s[2:]
        ano_full = f"20{yy}"
        print(f"  '{s}' → ano_epi={ano_full}, sem_epi={ww}")