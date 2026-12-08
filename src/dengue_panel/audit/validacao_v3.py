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
Validação v3: região e correlações corrigidas.
"""

import pandas as pd
import numpy as np
ARQ = BASE_DIR / 'processed' / 'base_analitica_dengue_2000_2025.parquet'

# ─── Carrega colunas necessárias (incluindo lags) ───
COLS = [
    "cod_mun", "ano_epi", "sem_epi", "casos_confirmados",
    "populacao_total", "uf_sigla", "regiao_sigla",
    "tmax_mean", "tmed_mean", "pr_sum",
    "tmax_mean_lag1", "tmax_mean_lag2", "tmax_mean_lag4",
    "pr_sum_lag1", "pr_sum_lag2", "pr_sum_lag4",
]
df = pd.read_parquet(ARQ, columns=COLS)

# ─── Cast defensivo ───
df["regiao_sigla"] = df["regiao_sigla"].astype("string").fillna("IGNORADO")
df["uf_sigla"] = df["uf_sigla"].astype("string").fillna("IGNORADO")
df["pop_f"] = pd.to_numeric(df["populacao_total"], errors="coerce").fillna(0)
df["casos_i"] = pd.to_numeric(df["casos_confirmados"], errors="coerce").fillna(0).astype("int64")

print(f"Total de linhas: {len(df):,}")
print(f"Região IGNORADO: {(df['regiao_sigla'] == 'IGNORADO').sum():,} "
      f"({(df['regiao_sigla'] == 'IGNORADO').mean()*100:.3f}%)")

# ─── 1. Incidência por região (CORRIGIDO) ───
print("\n" + "=" * 70)
print("INCIDÊNCIA POR REGIÃO (casos por 100k/ano)")
print("=" * 70)

# Deduplica população: 1 valor por (cod_mun, ano_epi)
pop_dedup = (
    df[["cod_mun", "ano_epi", "regiao_sigla", "pop_f"]]
    .drop_duplicates(["cod_mun", "ano_epi"])
)

casos_reg = (
    df.groupby(["ano_epi", "regiao_sigla"], as_index=False)["casos_i"]
    .sum()
    .rename(columns={"casos_i": "casos"})
)
pop_reg = (
    pop_dedup.groupby(["ano_epi", "regiao_sigla"], as_index=False)["pop_f"]
    .sum()
    .rename(columns={"pop_f": "populacao"})
)
reg = casos_reg.merge(pop_reg, on=["ano_epi", "regiao_sigla"], how="left")
reg["inc_100k"] = reg["casos"] / reg["populacao"] * 100000

# Média por região (excluindo 1999 e IGNORADO)
reg_clean = reg[(reg["ano_epi"] >= 2000) & (reg["regiao_sigla"] != "IGNORADO")]
media = reg_clean.groupby("regiao_sigla")["inc_100k"].agg(["mean", "max"]).round(1)
media.columns = ["inc_media", "inc_max"]
print(media.sort_values("inc_media", ascending=False).to_string())

# Incidência por região em anos epidêmicos
print("\nIncidência regional em anos-chave:")
for ano in [2013, 2015, 2019, 2023, 2024]:
    sub = reg_clean[reg_clean["ano_epi"] == ano]
    if len(sub):
        vals = sub.set_index("regiao_sigla")["inc_100k"].round(0).astype(int)
        print(f"  {ano}: {dict(vals)}")

# ─── 2. Correlação clima × casos (com lags) ───
print("\n" + "=" * 70)
print("CORRELAÇÃO CLIMA × CASOS (2010-2020)")
print("=" * 70)

sub = df[(df["ano_epi"] >= 2010) & (df["ano_epi"] <= 2020)].copy()

# Para evitar ruído de municípios com 0 casos, filtra municípios com pelo menos 10 casos no período
muns_ativos = (
    sub.groupby("cod_mun")["casos_i"].sum()
    .loc[lambda s: s >= 10].index
)
sub = sub[sub["cod_mun"].isin(muns_ativos)]
print(f"Municípios ativos (>10 casos 2010-2020): {len(muns_ativos):,}")
print(f"Registros após filtro: {len(sub):,}")

# Correlação pooled (nível observação)
print("\nCorrelação pooled (todas as observações):")
cols_corr = [
    "casos_i", "tmax_mean", "tmed_mean", "pr_sum",
    "pr_sum_lag1", "pr_sum_lag2", "pr_sum_lag4",
    "tmax_mean_lag1", "tmax_mean_lag2", "tmax_mean_lag4",
]
corr = sub[cols_corr].corr(numeric_only=True)
print(corr["casos_i"].round(4).to_string())

# Correlação nacional (por semana agregada)
print("\nCorrelação nacional (agregação por semana epi):")
nat = sub.groupby(["ano_epi", "sem_epi"], as_index=False).agg(
    casos=("casos_i", "sum"),
    tmax=("tmax_mean", "mean"),
    pr=("pr_sum", "mean"),
    pr_lag1=("pr_sum_lag1", "mean"),
    pr_lag2=("pr_sum_lag2", "mean"),
    pr_lag4=("pr_sum_lag4", "mean"),
    tmax_lag1=("tmax_mean_lag1", "mean"),
    tmax_lag2=("tmax_mean_lag2", "mean"),
    tmax_lag4=("tmax_mean_lag4", "mean"),
)
corr_nat = nat.drop(columns=["ano_epi", "sem_epi"]).corr()
print(corr_nat["casos"].round(3).to_string())

# ─── 3. Sazonalidade por região ───
print("\n" + "=" * 70)
print("SAZONALIDADE POR REGIÃO (pico semanal, 2010-2024)")
print("=" * 70)

sub2 = df[(df["ano_epi"] >= 2010) & (df["ano_epi"] <= 2024) & (df["regiao_sigla"] != "IGNORADO")]
sazo = sub2.groupby(["regiao_sigla", "sem_epi"], as_index=False)["casos_i"].sum()
for regiao in sorted(sazo["regiao_sigla"].unique()):
    sub_reg = sazo[sazo["regiao_sigla"] == regiao]
    pico = sub_reg.loc[sub_reg["casos_i"].idxmax()]
    top5 = sub_reg.nlargest(5, "casos_i")["sem_epi"].tolist()
    print(f"  {regiao}: pico semana {int(pico['sem_epi'])} "
          f"({int(pico['casos_i']):,} casos) | top5: {top5}")