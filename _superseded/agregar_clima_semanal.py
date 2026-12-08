"""
Agrega os dados climáticos diários do BR-DWGD em semanas epidemiológicas
(padrão CDC/MMWR, mesmo usado pelo SINAN) e cria lags temporais.
"""

import gc
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]  # was data root; now use dengue_panel.paths

ARQ_DIARIO = BASE_DIR / 'raw/climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'
ARQ_SAIDA = ARQ_DIARIO.parent / "dados_clima_semanal.parquet"

def cdc_epiweek(dates):
    """
    Calcula ano e semana epidemiológica no padrão CDC/MMWR.
    - Semana vai de domingo a sábado.
    - Semana 1 é a que contém pelo menos 4 dias do ano novo.
    Retorna (ano_epi, sem_epi) como arrays Int32 nullable.
    """
    dates = pd.to_datetime(dates)

    # Dia da semana com 0=domingo, 6=sábado (padrão CDC)
    dow_cdc = (dates.dt.weekday + 1) % 7

    # Sábado que encerra a semana epidemiológica da data
    saturday = dates + pd.to_timedelta(6 - dow_cdc, unit="D")
    epi_year = saturday.dt.year

    # Primeiro sábado do ano epidemiológico
    jan1 = pd.to_datetime(epi_year.astype(str) + "-01-01")
    jan1_cdc_dow = (jan1.dt.weekday + 1) % 7
    first_saturday = jan1 + pd.to_timedelta(6 - jan1_cdc_dow, unit="D")

    # Se 1º de janeiro é quinta/sexta/sábado, o primeiro sábado
    # pertence à semana final do ano anterior. Empurrar uma semana.
    move = jan1_cdc_dow.isin([4, 5, 6])
    first_saturday = first_saturday + pd.to_timedelta(move.astype(int) * 7, unit="D")

    epi_week = ((saturday - first_saturday).dt.days // 7) + 1

    return epi_year.astype("Int32"), epi_week.astype("Int32")

def agregar(df):
    """Agrega dados diários em semanais por município."""
    ano_epi, sem_epi = cdc_epiweek(df["date"])
    df["ano_epi"] = ano_epi
    df["sem_epi"] = sem_epi

    agg = (
        df.groupby(["cod_mun", "ano_epi", "sem_epi"], as_index=False)
        .agg(
            tmax_mean=("tmax", "mean"),
            tmin_mean=("tmin", "mean"),
            pr_sum=("pr", "sum"),        # acumulado semanal (mm)
            rh_mean=("rh", "mean"),
            eto_sum=("eto", "sum"),      # acumulado semanal (mm)
            rs_mean=("rs", "mean"),
            n_dias=("date", "count"),    # controle de qualidade
        )
    )
    # Temperatura média (derivada)
    agg["tmed_mean"] = (agg["tmax_mean"] + agg["tmin_mean"]) / 2
    return agg

def criar_lags(df, variaveis, max_lag=4):
    """Cria lags por município, respeitando a ordem temporal."""
    df = df.sort_values(["cod_mun", "ano_epi", "sem_epi"]).reset_index(drop=True)
    for var in variaveis:
        for lag in range(1, max_lag + 1):
            df[f"{var}_lag{lag}"] = df.groupby("cod_mun")[var].shift(lag)
    return df

def main():
    print(f"Lendo {ARQ_DIARIO.name} ...")
    df = pd.read_parquet(ARQ_DIARIO)
    print(f"  Registros: {len(df):,}")
    print(f"  Período: {df['date'].min()} a {df['date'].max()}")

    # Ordena por município e data (importante para shift)
    df = df.sort_values(["cod_mun", "date"]).reset_index(drop=True)

    print("\nAgregando em semanas epidemiológicas (CDC)...")
    agg = agregar(df)
    del df
    gc.collect()
    print(f"  Registros semanais: {len(agg):,}")

    # Diagnóstico: verifica se a agregação cobre o período esperado
    print(f"  Anos epi: {sorted(agg['ano_epi'].dropna().unique())}")
    print(f"  Semanas por município (média): "
          f"{agg.groupby('cod_mun').size().mean():.1f}")

    # Diagnóstico: quantos dias por semana em média?
    print(f"  n_dias: min={agg['n_dias'].min()}, "
          f"mediana={agg['n_dias'].median()}, max={agg['n_dias'].max()}")

    print("\nCriando lags temporais (1 a 4 semanas)...")
    variaveis_lag = ["tmax_mean", "tmin_mean", "tmed_mean",
                     "pr_sum", "rh_mean", "eto_sum"]
    agg = criar_lags(agg, variaveis_lag, max_lag=4)
    print(f"  Colunas finais: {len(agg.columns)}")

    print(f"\nSalvando em {ARQ_SAIDA.name} ...")
    agg.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"  ✓ {len(agg):,} registros")
    print(f"  Tamanho: {ARQ_SAIDA.stat().st_size / 1024**2:.1f} MB")

    print("\n=== AMOSTRA ===")
    print(agg[["cod_mun", "ano_epi", "sem_epi",
               "tmax_mean", "tmin_mean", "pr_sum", "rh_mean",
               "pr_sum_lag1", "pr_sum_lag4"]].head(10).to_string())

if __name__ == "__main__":
    main()