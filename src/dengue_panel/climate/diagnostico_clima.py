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
Diagnóstico completo do dataset climático BR-DWGD.
Investiga: distribuição de pr, padrões geográficos, padrões temporais,
outros indicadores, e valida o cálculo da semana CDC.
"""

import pandas as pd
import numpy as np
ARQ_DIARIO = BASE_DIR / 'raw' / 'climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)

SEP = "=" * 75

def secao(titulo):
    print(f"\n{SEP}\n{titulo}\n{SEP}")

def main():
    secao("1. CARREGAMENTO E ESTRUTURA")
    df = pd.read_parquet(ARQ_DIARIO)
    print(f"Registros    : {len(df):,}")
    print(f"Colunas      : {df.columns.tolist()}")
    print(f"Municípios   : {df['cod_mun'].nunique():,}")
    print(f"Período      : {df['date'].min()} a {df['date'].max()}")
    print(f"Tipos:\n{df.dtypes}")

    secao("2. VALORES AUSENTES POR COLUNA")
    na = df.isna().sum()
    na_pct = (na / len(df) * 100).round(3)
    resumo = pd.DataFrame({"nulos": na, "%": na_pct})
    print(resumo.to_string())

    secao("3. ESTATÍSTICAS DESCRITIVAS GLOBAIS")
    print(df[["tmax", "tmin", "pr", "rh", "eto", "rs"]].describe().round(4).to_string())

    secao("4. DISTRIBUIÇÃO DE PRECIPITAÇÃO (pr)")
    pr = df["pr"]
    print(f"Total de registros    : {len(pr):,}")
    print(f"pr == 0               : {(pr == 0).sum():,} ({(pr == 0).mean()*100:.2f}%)")
    print(f"pr > 0                : {(pr > 0).sum():,} ({(pr > 0).mean()*100:.2f}%)")
    print(f"pr < 0 (impossível)   : {(pr < 0).sum():,}")
    print(f"pr NaN                : {pr.isna().sum():,}")
    print(f"\nPercentis de pr (apenas valores > 0):")
    pr_pos = pr[pr > 0]
    if len(pr_pos) > 0:
        print(f"  min    : {pr_pos.min():.4f}")
        print(f"  p1     : {pr_pos.quantile(0.01):.4f}")
        print(f"  p25    : {pr_pos.quantile(0.25):.4f}")
        print(f"  mediana: {pr_pos.quantile(0.50):.4f}")
        print(f"  p75    : {pr_pos.quantile(0.75):.4f}")
        print(f"  p99    : {pr_pos.quantile(0.99):.4f}")
        print(f"  max    : {pr_pos.max():.4f}")

    secao("5. PROPORÇÃO DE pr==0 POR MUNICÍPIO")
    prop_zero = (
        df.assign(zero=(df["pr"] == 0).astype(int))
        .groupby("cod_mun")["zero"]
        .mean()
    )
    print(f"Municípios com 100% de pr==0 : {(prop_zero == 1.0).sum():,}")
    print(f"Municípios com > 90% pr==0   : {(prop_zero > 0.90).sum():,}")
    print(f"Municípios com > 50% pr==0   : {(prop_zero > 0.50).sum():,}")
    print(f"Municípios com < 10% pr==0   : {(prop_zero < 0.10).sum():,}")
    print(f"\nDistribuição de proporção de pr==0:")
    print(prop_zero.describe().round(4).to_string())

    # Top 10 municípios com mais zeros
    print("\nTop 10 municípios com MAIOR proporção de pr==0:")
    top = prop_zero.sort_values(ascending=False).head(10)
    for cod, prop in top.items():
        print(f"  {cod}: {prop*100:.1f}%")

    print("\nTop 10 municípios com MENOR proporção de pr==0:")
    top = prop_zero.sort_values(ascending=True).head(10)
    for cod, prop in top.items():
        print(f"  {cod}: {prop*100:.1f}%")

    secao("6. PROPORÇÃO DE pr==0 POR ANO")
    df["ano"] = pd.to_datetime(df["date"]).dt.year
    por_ano = df.groupby("ano").apply(
        lambda g: pd.Series({
            "n": len(g),
            "pr_zero_pct": (g["pr"] == 0).mean() * 100,
            "pr_media": g["pr"].mean(),
            "pr_mediana_pos": g.loc[g["pr"] > 0, "pr"].median(),
        })
    ).round(4)
    print(por_ano.to_string())

    secao("7. PROPORÇÃO DE pr==0 POR MÊS")
    df["mes"] = pd.to_datetime(df["date"]).dt.month
    por_mes = df.groupby("mes").apply(
        lambda g: pd.Series({
            "n": len(g),
            "pr_zero_pct": (g["pr"] == 0).mean() * 100,
            "pr_media": g["pr"].mean(),
        })
    ).round(4)
    print(por_mes.to_string())

    secao("8. COMPARAÇÃO DE MUNICÍPIOS-CHAVE (data 2000-01-15)")
    alvos = {
        "1100015": "Alta Floresta D'Oeste/RO",
        "3550308": "São Paulo/SP",
        "1302603": "Manaus/AM",
        "4314902": "Porto Alegre/RS",
        "5300108": "Brasília/DF",
    }
    for cod, nome in alvos.items():
        sub = df[(df["cod_mun"] == cod) & (df["date"] == "2000-01-15")]
        if len(sub) > 0:
            r = sub.iloc[0]
            print(f"{cod} ({nome}):")
            print(f"  tmax={r['tmax']:.2f}  tmin={r['tmin']:.2f}  "
                  f"pr={r['pr']:.4f}  rh={r['rh']:.2f}  "
                  f"eto={r['eto']:.4f}  rs={r['rs']:.2f}")
        else:
            print(f"{cod} ({nome}): SEM DADOS em 2000-01-15")

    secao("9. SÉRIE TEMPORAL DE 1100015 EM JAN/2000 (10 dias)")
    sub = df[(df["cod_mun"] == "1100015") &
             (df["date"] >= "2000-01-01") &
             (df["date"] <= "2000-01-10")].sort_values("date")
    print(sub[["date", "tmax", "tmin", "pr", "rh", "eto", "rs"]].to_string(index=False))

    secao("10. SÉRIE TEMPORAL DE 3550308 (SP) EM JAN/2000 (10 dias)")
    sub = df[(df["cod_mun"] == "3550308") &
             (df["date"] >= "2000-01-01") &
             (df["date"] <= "2000-01-10")].sort_values("date")
    print(sub[["date", "tmax", "tmin", "pr", "rh", "eto", "rs"]].to_string(index=False))

    secao("11. COMPARAÇÃO COM REFERÊNCIAS INMET (jan/2000)")
    print("Referências aproximadas (média histórica janeiro):")
    print("  São Paulo   : ~230 mm no mês | ~237 mm em janeiro")
    print("  Manaus      : ~260 mm no mês")
    print("  Porto Alegre: ~110 mm no mês")
    print("\nSoma de pr para janeiro/2000 por município:")
    for cod, nome in alvos.items():
        sub = df[(df["cod_mun"] == cod) &
                 (df["date"] >= "2000-01-01") &
                 (df["date"] <= "2000-01-31")]
        if len(sub) > 0:
            print(f"  {cod} ({nome}): soma={sub['pr'].sum():.2f} | "
                  f"n_dias={len(sub)} | "
                  f"pr_max={sub['pr'].max():.2f}")

    secao("12. VERIFICAÇÃO DO CÁLCULO CDC (Thursday-based)")
    def cdc_epiweek(dates):
        dates = pd.to_datetime(dates)
        dow_sun0 = (dates.dt.weekday + 1) % 7
        thursday = dates + pd.to_timedelta(4 - dow_sun0, unit="D")
        epi_year = thursday.dt.year
        jan1 = pd.to_datetime(epi_year.astype(str) + "-01-01")
        jan1_dow_sun0 = (jan1.dt.weekday + 1) % 7
        days_to_thu = (4 - jan1_dow_sun0) % 7
        first_thu = jan1 + pd.to_timedelta(days_to_thu, unit="D")
        epi_week = ((thursday - first_thu).dt.days // 7) + 1
        return epi_year.astype("Int32"), epi_week.astype("Int32")

    # Datas de referência conhecidas
    testes = pd.to_datetime([
        "2000-01-01",  # sábado — pertence à semana 52 de 1999
        "2000-01-02",  # domingo — semana 1 de 2000
        "2000-01-08",  # sábado — semana 1 de 2000
        "2000-01-09",  # domingo — semana 2 de 2000
        "2010-01-03",  # domingo — semana 1 de 2010
        "2020-01-05",  # domingo — semana 1 de 2020
        "2020-12-31",  # quinta — semana 53 de 2020
        "2004-01-01",  # quinta — semana 1 de 2004
        "2014-12-31",  # quarta — semana 1 de 2015
    ])
    ano, sem = cdc_epiweek(testes)
    print("Validação com datas conhecidas:")
    for d, a, s in zip(testes, ano, sem):
        print(f"  {d.date()} ({d.day_name()[:3]}): ano_epi={a}, sem_epi={s}")

    # Teste em massa: aplicar no df e ver se há sem_epi == 0 ou > 53
    print("\nAplicando no dataset completo:")
    ano_full, sem_full = cdc_epiweek(df["date"])
    print(f"  sem_epi min     : {sem_full.min()}")
    print(f"  sem_epi max     : {sem_full.max()}")
    print(f"  sem_epi == 0    : {(sem_full == 0).sum():,}")
    print(f"  sem_epi > 53    : {(sem_full > 53).sum():,}")
    print(f"  sem_epi == 1    : {(sem_full == 1).sum():,}")

    # Amostra de casos com sem_epi == 0 (se houver)
    if (sem_full == 0).sum() > 0:
        print("\n  Amostra de registros com sem_epi == 0:")
        mask = sem_full == 0
        amostra = df.loc[mask, ["date"]].head(10)
        print(amostra.to_string(index=False))

    secao("13. VERIFICAÇÃO ADICIONAL — COLUNAS tmax/tmin/rh/eto/rs")
    for col in ["tmax", "tmin", "rh", "eto", "rs"]:
        s = df[col]
        print(f"{col:6s}: min={s.min():>10.4f} | "
              f"mediana={s.median():>10.4f} | "
              f"max={s.max():>10.4f} | "
              f"NaN={s.isna().sum():,} | "
              f"zeros={((s == 0).sum()):,}")

    secao("14. RESUMO FINAL")
    problemas = []
    if (df["pr"] == 0).mean() > 0.5:
        problemas.append("pr tem > 50% de zeros")
    if (sem_full == 0).sum() > 0:
        problemas.append(f"CDC tem {(sem_full == 0).sum():,} registros com sem_epi=0")
    if (sem_full > 53).sum() > 0:
        problemas.append(f"CDC tem {(sem_full > 53).sum():,} registros com sem_epi>53")
    if df["pr"].isna().mean() > 0.1:
        problemas.append("pr tem > 10% de NaN")

    if problemas:
        print("⚠ PROBLEMAS DETECTADOS:")
        for p in problemas:
            print(f"  - {p}")
    else:
        print("✓ Nenhum problema crítico detectado.")

if __name__ == "__main__":
    main()