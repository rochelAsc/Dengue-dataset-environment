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
Agregação de clima diário em semanas epidemiológicas (CDC/MMWR — Thursday-based).
Versão final: BR-DWGD (2000-2020) + NASA POWER (2021-2025).
"""

import gc
import pandas as pd
import numpy as np
ARQ_DIARIO = BASE_DIR / 'raw' / 'climate' / 'parquets' / 'dados_clima_diario_unificado.parquet'
ARQ_SAIDA = ARQ_DIARIO.parent / "dados_clima_semanal.parquet"

def cdc_epiweek(dates):
    """Semana epidemiológica CDC/MMWR (regra da quinta-feira)."""
    dates = pd.to_datetime(dates)
    if isinstance(dates, pd.DatetimeIndex):
        dates = dates.to_series().reset_index(drop=True)
    dow_sun0 = (dates.dt.weekday + 1) % 7
    thursday = dates + pd.to_timedelta(4 - dow_sun0, unit="D")
    epi_year = thursday.dt.year
    jan1 = pd.to_datetime(epi_year.astype(str) + "-01-01")
    jan1_dow = (jan1.dt.weekday + 1) % 7
    days_to_thu = (4 - jan1_dow) % 7
    first_thu = jan1 + pd.to_timedelta(days_to_thu, unit="D")
    epi_week = ((thursday - first_thu).dt.days // 7) + 1
    return epi_year.astype("Int32"), epi_week.astype("Int32")

def validar_cdc():
    """Roda casos conhecidos antes de aplicar no dataset."""
    testes = pd.to_datetime([
        "2000-01-01", "2000-01-02", "2000-01-08", "2000-01-09",
        "2004-01-01", "2010-01-03", "2014-12-31", "2020-01-05", "2020-12-31",
    ])
    ano, sem = cdc_epiweek(testes)
    print("Validação CDC:")
    for d, a, s in zip(testes, ano, sem):
        print(f"  {d.date()} ({d.day_name()[:3]}): ano={a}, sem={s}")
    assert (sem == 0).sum() == 0, "CDC gerou sem_epi=0"
    assert (sem > 53).sum() == 0, "CDC gerou sem_epi>53"
    print("  ✓ Todos os casos válidos\n")

def soma_com_nan(serie):
    """Soma que retorna NaN quando todos os valores são NaN."""
    return serie.sum(min_count=1)

def main():
    validar_cdc()

    print(f"Lendo {ARQ_DIARIO.name} ...")
    df = pd.read_parquet(ARQ_DIARIO)
    print(f"  Registros: {len(df):,}")

    df["date"] = pd.to_datetime(df["date"])
    print(f"  Período: {df['date'].min().date()} a {df['date'].max().date()}")

    # Diagnóstico de cobertura por período (pré e pós-corte BR-DWGD/NASA)
    print("\nCobertura por variável e período:")
    corte = pd.Timestamp("2020-08-01")
    for periodo_nome, mask in [
        ("2000-01 a 2020-07 (BR-DWGD)", df["date"] < corte),
        ("2020-08 a 2025-12 (NASA)",    df["date"] >= corte),
    ]:
        sub = df[mask]
        if len(sub) == 0:
            print(f"  {periodo_nome}: SEM DADOS")
            continue
        print(f"  {periodo_nome}: {len(sub):,} registros")
        for col in ["tmax", "tmin", "pr", "rh", "eto", "rs"]:
            pct = sub[col].notna().mean() * 100
            print(f"    {col}: {pct:.1f}% preenchido")

    # Ordenar
    df = df.sort_values(["cod_mun", "date"]).reset_index(drop=True)

    # Aplicar CDC
    print("\nCalculando semanas epidemiológicas...")
    ano_epi, sem_epi = cdc_epiweek(df["date"])
    df["ano_epi"] = ano_epi
    df["sem_epi"] = sem_epi

    print(f"  sem_epi min: {df['sem_epi'].min()}")
    print(f"  sem_epi max: {df['sem_epi'].max()}")
    print(f"  sem_epi == 0: {(df['sem_epi'] == 0).sum():,}")

    # Agregar (com min_count=1 para preservar NaN)
    print("\nAgregando...")
    agg = (
        df.groupby(["cod_mun", "ano_epi", "sem_epi"], as_index=False)
        .agg(
            tmax_mean=("tmax", "mean"),
            tmin_mean=("tmin", "mean"),
            pr_sum=("pr", soma_com_nan),        # NaN se todos NaN
            rh_mean=("rh", "mean"),
            eto_sum=("eto", soma_com_nan),      # NaN se todos NaN
            rs_mean=("rs", "mean"),
            n_dias=("date", "count"),           # dias totais na semana
            n_dias_tmax=("tmax", "count"),      # dias com tmax válido
            n_dias_pr=("pr", "count"),          # dias com pr válido
        )
    )
    agg["tmed_mean"] = (agg["tmax_mean"] + agg["tmin_mean"]) / 2

    del df
    gc.collect()
    print(f"  Registros semanais: {len(agg):,}")

    # Validação
    print(f"\n  n_dias: min={agg['n_dias'].min()} | "
          f"mediana={agg['n_dias'].median()} | max={agg['n_dias'].max()}")
    print(f"  n_dias_tmax: min={agg['n_dias_tmax'].min()} | "
          f"mediana={agg['n_dias_tmax'].median()} | max={agg['n_dias_tmax'].max()}")
    print(f"  Semanas com n_dias<7: {(agg['n_dias'] < 7).sum():,} "
          f"({(agg['n_dias'] < 7).mean()*100:.2f}%)")
    print(f"  Semanas sem dado climático (n_dias_tmax=0): "
          f"{(agg['n_dias_tmax'] == 0).sum():,}")

    # Distribuição de NaN em tmax_mean e pr_sum por período
    print("\nCobertura semanal por período (após agregação):")
    mask_pos = (agg["ano_epi"] >= 2021) | (
        (agg["ano_epi"] == 2020) & (agg["sem_epi"] >= 32)
    )
    for periodo_nome, mask in [
        ("2000-2020 (BR-DWGD)", ~mask_pos),
        ("2021-2025 (NASA)",    mask_pos),
    ]:
        sub = agg[mask]
        if len(sub) == 0:
            continue
        print(f"  {periodo_nome}: {len(sub):,} semanas")
        for col in ["tmax_mean", "pr_sum", "rh_mean", "eto_sum"]:
            pct = sub[col].notna().mean() * 100
            print(f"    {col}: {pct:.1f}% preenchido")

    # Sanidade: 1100015 em janeiro/2000 e em janeiro/2024
    print("\n  Sanidade 1100015 (jan/2000, BR-DWGD):")
    amostra = agg[(agg["cod_mun"] == "1100015") &
                  (agg["ano_epi"] == 2000) &
                  (agg["sem_epi"] <= 3)]
    print(amostra[["ano_epi", "sem_epi", "tmax_mean", "pr_sum",
                   "rh_mean", "eto_sum", "n_dias_tmax"]].to_string(index=False))

    print("\n  Sanidade 1100015 (jan/2024, NASA):")
    amostra = agg[(agg["cod_mun"] == "1100015") &
                  (agg["ano_epi"] == 2024) &
                  (agg["sem_epi"] <= 3)]
    print(amostra[["ano_epi", "sem_epi", "tmax_mean", "pr_sum",
                   "rh_mean", "eto_sum", "n_dias_tmax"]].to_string(index=False))

    # Lags
    print("\nCriando lags (1 a 4 semanas)...")
    agg = agg.sort_values(["cod_mun", "ano_epi", "sem_epi"]).reset_index(drop=True)
    for var in ["tmax_mean", "tmin_mean", "tmed_mean",
                "pr_sum", "rh_mean", "eto_sum"]:
        for lag in range(1, 5):
            agg[f"{var}_lag{lag}"] = agg.groupby("cod_mun")[var].shift(lag)

    print(f"  Colunas finais: {len(agg.columns)}")

    # Verificação de duplicatas
    n_dup = agg.duplicated(["cod_mun", "ano_epi", "sem_epi"]).sum()
    print(f"  Duplicatas: {n_dup}")

    print(f"\nSalvando em {ARQ_SAIDA.name} ...")
    agg.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"  ✓ {len(agg):,} registros | "
          f"{ARQ_SAIDA.stat().st_size / 1024**2:.1f} MB")

if __name__ == "__main__":
    main()