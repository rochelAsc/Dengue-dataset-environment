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
Sanity check completo do dataset climático BR-DWGD.
Investiga pr=0, NaN mascarados, padrões regionais e valida a agregação semanal.
"""

import pandas as pd
import numpy as np
ARQ_DIARIO = BASE_DIR / 'raw' / 'climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'
ARQ_SEMANAL = BASE_DIR / 'raw' / 'climate' / 'parquets' / 'dados_clima_semanal.parquet'

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_rows", 100)

SEP = "=" * 78

def secao(t):
    print(f"\n{SEP}\n{t}\n{SEP}")

def main():
    # ----------------------------------------------------------------
    secao("1. CARREGAMENTO")
    print(f"Lendo diário: {ARQ_DIARIO.name}")
    df = pd.read_parquet(ARQ_DIARIO)
    df["date"] = pd.to_datetime(df["date"])
    print(f"  {len(df):,} registros")

    print(f"\nLendo semanal: {ARQ_SEMANAL.name}")
    sem = pd.read_parquet(ARQ_SEMANAL)
    print(f"  {len(sem):,} registros")

    # ----------------------------------------------------------------
    secao("2. INVESTIGAÇÃO DIRETA — 1100015 (Alta Floresta D'Oeste/RO) em jan/2000")
    sub = df[(df["cod_mun"] == "1100015") &
             (df["date"] >= "2000-01-01") &
             (df["date"] <= "2000-01-31")].sort_values("date")
    print(sub[["date", "tmax", "tmin", "pr", "rh", "eto", "rs"]].to_string(index=False))

    print(f"\n  pr: NaN = {sub['pr'].isna().sum()} | "
          f"zeros = {(sub['pr'] == 0).sum()} | "
          f"> 0 = {(sub['pr'] > 0).sum()}")
    print(f"  pr único valor: {sub['pr'].dropna().unique()[:10]}")
    print(f"  Soma pr jan/2000: {sub['pr'].sum():.4f}")
    print(f"  Média rh jan/2000: {sub['rh'].mean():.2f}")

    # ----------------------------------------------------------------
    secao("3. VERIFICAÇÃO DE NaN vs ZEROS EM pr (nacional)")
    n_total = len(df)
    n_nan = df["pr"].isna().sum()
    n_zero = (df["pr"] == 0).sum()
    n_pos = (df["pr"] > 0).sum()
    print(f"Total        : {n_total:>12,}")
    print(f"NaN          : {n_nan:>12,} ({n_nan/n_total*100:.3f}%)")
    print(f"Zero         : {n_zero:>12,} ({n_zero/n_total*100:.3f}%)")
    print(f"> 0          : {n_pos:>12,} ({n_pos/n_total*100:.3f}%)")

    # ----------------------------------------------------------------
    secao("4. NaN POR MUNICÍPIO — existe município inteiramente NaN?")
    na_por_mun = df.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    print(f"Municípios com 100% de pr NaN : {(na_por_mun == 1.0).sum():,}")
    print(f"Municípios com > 50% pr NaN   : {(na_por_mun > 0.5).sum():,}")
    print(f"Municípios com > 10% pr NaN   : {(na_por_mun > 0.1).sum():,}")
    print(f"Municípios com 0% pr NaN      : {(na_por_mun == 0).sum():,}")
    print(f"\nDistribuição da proporção de NaN em pr:")
    print(na_por_mun.describe().round(4).to_string())

    if (na_por_mun > 0.5).sum() > 0:
        print(f"\nMunicípios com > 50% de pr NaN:")
        top_nan = na_por_mun[na_por_mun > 0.5].sort_values(ascending=False).head(20)
        for cod, prop in top_nan.items():
            print(f"  {cod}: {prop*100:.1f}% NaN")

    # ----------------------------------------------------------------
    secao("5. ANO POR MUNICÍPIO — 1100015 ao longo de toda a série")
    sub_11 = df[df["cod_mun"] == "1100015"].copy()
    sub_11["ano"] = sub_11["date"].dt.year
    resumo = sub_11.groupby("ano").agg(
        n=("pr", "count"),
        nan=("pr", lambda x: x.isna().sum()),
        zeros=("pr", lambda x: (x == 0).sum()),
        soma_pr=("pr", "sum"),
        media_pr=("pr", "mean"),
        max_pr=("pr", "max"),
    ).round(3)
    print(resumo.to_string())

    # ----------------------------------------------------------------
    secao("6. COMPARAÇÃO ENTRE MUNICÍPIOS DE RONDÔNIA (jan/2000)")
    # Lista de municípios de RO
    ro_muns = df[df["cod_mun"].str.startswith("11")]["cod_mun"].unique()[:10]
    print(f"Total de municípios em RO: {df[df['cod_mun'].str.startswith('11')]['cod_mun'].nunique()}")
    print(f"\nPrimeiros 10 códigos de RO:")
    for cod in ro_muns[:10]:
        sub = df[(df["cod_mun"] == cod) &
                 (df["date"] >= "2000-01-01") &
                 (df["date"] <= "2000-01-31")]
        print(f"  {cod}: soma_pr={sub['pr'].sum():.2f} | "
              f"max={sub['pr'].max():.2f} | "
              f"NaN={sub['pr'].isna().sum()} | "
              f"zeros={(sub['pr'] == 0).sum()}")

    # ----------------------------------------------------------------
    secao("7. TOP 20 MUNICÍPIOS COM MENOR pr_sum SEMANAL MÉDIA")
    media_sem = sem.groupby("cod_mun")["pr_sum"].mean().sort_values()
    print("Menores 20:")
    for cod, val in media_sem.head(20).items():
        print(f"  {cod}: média semanal = {val:.4f} mm")

    print("\nMaiores 20:")
    for cod, val in media_sem.tail(20).items():
        print(f"  {cod}: média semanal = {val:.4f} mm")

    # ----------------------------------------------------------------
    secao("8. DISTRIBUIÇÃO NACIONAL DE pr_sum SEMANAL")
    print(sem["pr_sum"].describe(percentiles=[0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).round(3).to_string())
    print(f"\nSemanas com pr_sum = 0  : {(sem['pr_sum'] == 0).sum():,} ({(sem['pr_sum'] == 0).mean()*100:.2f}%)")
    print(f"Semanas com pr_sum < 1  : {(sem['pr_sum'] < 1).sum():,} ({(sem['pr_sum'] < 1).mean()*100:.2f}%)")
    print(f"Semanas com pr_sum > 200: {(sem['pr_sum'] > 200).sum():,} ({(sem['pr_sum'] > 200).mean()*100:.2f}%)")
    print(f"Semanas com pr_sum NaN  : {sem['pr_sum'].isna().sum():,}")

    # ----------------------------------------------------------------
    secao("9. TEMPERATURA — VALIDAÇÃO CRUZADA")
    print("Distribuição de tmax_mean semanal:")
    print(sem["tmax_mean"].describe(percentiles=[0.01, 0.5, 0.99]).round(3).to_string())
    print("\nDistribuição de tmin_mean semanal:")
    print(sem["tmin_mean"].describe(percentiles=[0.01, 0.5, 0.99]).round(3).to_string())
    print(f"\nSemanas com tmax_mean < 0: {(sem['tmax_mean'] < 0).sum()}")
    print(f"Semanas com tmin_mean < -10: {(sem['tmin_mean'] < -10).sum()}")
    print(f"Semanas com tmax_mean > 45: {(sem['tmax_mean'] > 45).sum()}")

    # ----------------------------------------------------------------
    secao("10. PADRÃO SAZONAL — pr_sum MÉDIA POR SEMANA EPI")
    por_sem = sem.groupby("sem_epi")["pr_sum"].mean()
    print("Média nacional de pr_sum por semana epidemiológica:")
    for s in range(1, 54, 4):
        if s in por_sem.index:
            print(f"  Semana {s:>2}: {por_sem[s]:.2f} mm")

    # ----------------------------------------------------------------
    secao("11. ANOMALIA: MUNICÍPIOS COM pr_sum=0 EM TODAS AS SEMANAS")
    mun_zero = sem.groupby("cod_mun").agg(
        n_semanas=("pr_sum", "size"),
        n_zero=("pr_sum", lambda x: (x == 0).sum()),
    )
    mun_zero["pct_zero"] = mun_zero["n_zero"] / mun_zero["n_semanas"]
    criticos = mun_zero[mun_zero["pct_zero"] > 0.5]
    print(f"Municípios com > 50% de semanas com pr_sum=0: {len(criticos)}")
    if len(criticos) > 0:
        print(criticos.sort_values("pct_zero", ascending=False).head(20).to_string())

    # ----------------------------------------------------------------
    secao("12. VERIFICAÇÃO FINAL: LAGS")
    colunas_lag = [c for c in sem.columns if "_lag" in c]
    print(f"Colunas de lag encontradas: {len(colunas_lag)}")
    for col in colunas_lag[:6]:
        n_nan = sem[col].isna().sum()
        print(f"  {col}: NaN={n_nan:,} ({n_nan/len(sem)*100:.2f}%)")
    print("\nLags de pr_sum em 1100015 (primeiras 10 semanas):")
    cols = ["cod_mun", "ano_epi", "sem_epi", "pr_sum",
            "pr_sum_lag1", "pr_sum_lag2", "pr_sum_lag3", "pr_sum_lag4"]
    sub = sem[sem["cod_mun"] == "1100015"].head(10)[cols]
    print(sub.to_string(index=False))

    # ----------------------------------------------------------------
    secao("13. CONCLUSÃO AUTOMÁTICA")
    problemas = []
    if (sem["pr_sum"] == 0).mean() > 0.15:
        problemas.append(f"pr_sum semanal com {(sem['pr_sum']==0).mean()*100:.1f}% de zeros (alto)")
    if len(criticos) > 50:
        problemas.append(f"{len(criticos)} municípios com > 50% de semanas com pr_sum=0")
    if (na_por_mun > 0.5).sum() > 10:
        problemas.append(f"{(na_por_mun > 0.5).sum()} municípios com > 50% de pr NaN")
    if sem["tmax_mean"].isna().mean() > 0.05:
        problemas.append("tmax_mean com > 5% NaN nas semanas")

    if problemas:
        print("⚠ PROBLEMAS DETECTADOS:")
        for p in problemas:
            print(f"  - {p}")
        print("\nAção sugerida:")
        if (sem["pr_sum"] == 0).mean() > 0.15:
            print("  → Verificar se o BR-DWGD tem viés em regiões específicas")
            print("  → Considerar complementar com NASA POWER ou ERA5-Land")
    else:
        print("✓ Dataset dentro dos parâmetros esperados.")

    # ----------------------------------------------------------------
    secao("14. PADRÃO GEOGRÁFICO — pr_sum MÉDIO POR UF")
    sem["uf"] = sem["cod_mun"].str[:2]
    por_uf = sem.groupby("uf")["pr_sum"].agg(["mean", "count"]).round(2)
    por_uf.columns = ["pr_sum_medio", "n_semanas"]
    print(por_uf.to_string())

if __name__ == "__main__":
    main()