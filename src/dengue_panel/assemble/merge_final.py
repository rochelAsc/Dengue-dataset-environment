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
Merge final: SINAN + População + Clima + Socioambiental → base analítica.
Estratégia: grade município × semana + left joins.
"""

import gc
import numpy as np
import pandas as pd
DIR_SINAN    = BASE_DIR / "raw/dengue" / "sinan_dengue_2000_2025_harmonizado.parquet"
DIR_POP      = BASE_DIR / "raw/population" / "dados_populacao_parquet"
DIR_CLIMA    = BASE_DIR / "raw/climate" / "parquets"
DIR_SOCIO    = BASE_DIR / "raw/socio"

ARQ_SAIDA         = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"
ARQ_SINAN_SEMANAL = BASE_DIR / "interim" / "sinan_semanal_agregado.parquet"

def validar_paths():
    obrigatorios = {
        "SINAN": DIR_SINAN,
        "pop_mun_ano": DIR_POP / "pop_mun_ano.parquet",
        "clima_semanal": DIR_CLIMA / "dados_clima_semanal.parquet",
        "pib": DIR_SOCIO / "pib_municipal_anual.parquet",
        "idhm": DIR_SOCIO / "idhm_municipal.parquet",
        "gini": DIR_SOCIO / "gini_municipal.parquet",
        "densidade": DIR_SOCIO / "densidade_demografica.parquet",
        "uf_regiao": DIR_SOCIO / "municipio_uf_regiao.parquet",
    }
    faltando = []
    for nome, p in obrigatorios.items():
        if not p.exists():
            faltando.append(f"  ✗ {nome}: {p}")
        else:
            print(f"  ✓ {nome}: {p.name}")
    if faltando:
        print("\n❌ Arquivos faltando:")
        print("\n".join(faltando))
        raise FileNotFoundError("Arquivos obrigatórios não encontrados")

# ─── ETAPA 1: Agregação do SINAN ────────────────────────────────
def agregar_sinan():
    if ARQ_SINAN_SEMANAL.exists():
        print(f"✓ {ARQ_SINAN_SEMANAL.name} já existe, reutilizando.")
        return pd.read_parquet(ARQ_SINAN_SEMANAL)

    print(f"Lendo SINAN (só colunas necessárias)...")
    cols = [
        "cod_mun", "ano_epi", "sem_epi",
        "classificacao_final", "evolucao_padrao",
        "hospitalizado", "sexo", "faixa_etaria",
    ]
    df = pd.read_parquet(DIR_SINAN, columns=cols)
    print(f"  {len(df):,} registros brutos")

    df = df.dropna(subset=["cod_mun", "ano_epi", "sem_epi"]).copy()
    df["cod_mun"] = df["cod_mun"].astype(str).str.zfill(7)
    df["ano_epi"] = df["ano_epi"].astype("Int32")
    df["sem_epi"] = df["sem_epi"].astype("Int32")

    print("Agregando por município × semana...")
    grp = df.groupby(["cod_mun", "ano_epi", "sem_epi"], observed=True)

    agg = grp.agg(
        casos_notificados=("classificacao_final", "size"),
        casos_confirmados=("classificacao_final", lambda x: (x == "Confirmado").sum()),
        casos_descartados=("classificacao_final", lambda x: (x == "Descartado").sum()),
        obitos_dengue=("evolucao_padrao", lambda x: (x == "Obito por dengue").sum()),
        obitos_outras=("evolucao_padrao", lambda x: (x == "Obito por outras causas").sum()),
        hospitalizados=("hospitalizado", "sum"),
    ).reset_index()
    print(f"  Após agregação base: {len(agg):,}")

    print("  Breakdown por sexo...")
    agg_sexo = (
        df.groupby(["cod_mun", "ano_epi", "sem_epi", "sexo"], observed=True)
        .size().unstack(fill_value=0)
    )
    agg_sexo.columns = [f"casos_sexo_{str(c)[:3].lower()}" for c in agg_sexo.columns]
    agg_sexo = agg_sexo.reset_index()
    agg = agg.merge(agg_sexo, on=["cod_mun", "ano_epi", "sem_epi"], how="left")
    del agg_sexo

    print("  Breakdown por faixa etária...")
    agg_faixa = (
        df.groupby(["cod_mun", "ano_epi", "sem_epi", "faixa_etaria"], observed=True)
        .size().unstack(fill_value=0)
    )
    if "Ignorado" in agg_faixa.columns:
        agg_faixa = agg_faixa.drop(columns=["Ignorado"])
    agg_faixa.columns = [
        "casos_idade_" + str(c).replace("-", "_").replace("<", "menor")
                                  .replace("+", "mais")
        for c in agg_faixa.columns
    ]
    agg_faixa = agg_faixa.reset_index()
    agg = agg.merge(agg_faixa, on=["cod_mun", "ano_epi", "sem_epi"], how="left")
    del agg_faixa

    agg = agg.fillna(0)
    for c in agg.columns:
        if c not in ["cod_mun", "ano_epi", "sem_epi"]:
            agg[c] = agg[c].astype("int32")

    print(f"  Shape agregado final: {agg.shape}")
    agg.to_parquet(ARQ_SINAN_SEMANAL, index=False, compression="snappy")
    print(f"  ✓ Salvo em {ARQ_SINAN_SEMANAL.name}")
    del df; gc.collect()
    return agg

# ─── ETAPA 2: Interpolação IDHM/Gini ────────────────────────────
def interpolar_idhm_gini():
    print("\nInterpolando IDHM e Gini para 2000-2025...")
    idhm = pd.read_parquet(DIR_SOCIO / "idhm_municipal.parquet")
    gini = pd.read_parquet(DIR_SOCIO / "gini_municipal.parquet")

    base = idhm.merge(gini, on=["cod_mun", "ano"], how="outer")
    base["cod_mun"] = base["cod_mun"].astype(str).str.zfill(7)

    anos = list(range(2000, 2026))
    muns = base["cod_mun"].unique()
    grade = pd.MultiIndex.from_product(
        [muns, anos], names=["cod_mun", "ano"]
    ).to_frame(index=False)

    base = grade.merge(base, on=["cod_mun", "ano"], how="left")
    base = base.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

    for var in ["idhm", "gini"]:
        base[var] = base.groupby("cod_mun")[var].transform(
            lambda s: s.interpolate(method="linear", limit_direction="both")
        )
        base[var] = base.groupby("cod_mun")[var].transform(lambda s: s.ffill().bfill())

    print(f"  Shape interpolado: {base.shape}")
    return base

# ─── ETAPA 3: Grade município × semana ──────────────────────────
def construir_grade(clima, sinan_agg):
    print("\nConstruindo grade município × semana...")

    chaves_clima = clima[["ano_epi", "sem_epi"]].drop_duplicates()
    chaves_sinan = sinan_agg[["ano_epi", "sem_epi"]].drop_duplicates()
    chaves = (
        pd.concat([chaves_clima, chaves_sinan])
        .drop_duplicates()
        .reset_index(drop=True)
    )

    pop = pd.read_parquet(DIR_POP / "pop_mun_ano.parquet", columns=["cod_mun"])
    muns = pd.DataFrame({"cod_mun": pop["cod_mun"].unique()})

    print(f"  Municípios: {len(muns):,}")
    print(f"  Semanas válidas: {len(chaves):,}")
    print(f"  Grade esperada: {len(muns) * len(chaves):,}")

    grade = muns.merge(chaves, how="cross")
    print(f"  Grade final: {len(grade):,}")
    return grade

# ─── MAIN ──────────────────────────────────────────────────────
def main():
    print("Validando paths...")
    validar_paths()

    sinan_agg = agregar_sinan()

    print("\nLendo clima semanal...")
    clima = pd.read_parquet(DIR_CLIMA / "dados_clima_semanal.parquet")
    print(f"  {len(clima):,} registros, {clima.shape[1]} colunas")

    grade = construir_grade(clima, sinan_agg)

    print("\nJuntando SINAN...")
    base = grade.merge(sinan_agg, on=["cod_mun", "ano_epi", "sem_epi"], how="left")
    cols_casos = [c for c in base.columns
                  if c.startswith(("casos_", "obitos_")) or c == "hospitalizados"]
    for c in cols_casos:
        if base[c].dtype == "float64":
            base[c] = base[c].fillna(0).astype("int32")

    print("Juntando clima...")
    base = base.merge(clima, on=["cod_mun", "ano_epi", "sem_epi"], how="left")
    del clima; gc.collect()

    print("Juntando população (por ano)...")
    pop = pd.read_parquet(DIR_POP / "pop_mun_ano.parquet")
    pop["cod_mun"] = pop["cod_mun"].astype(str).str.zfill(7)
    pop = pop.rename(columns={"ano": "ano_epi"})
    base = base.merge(pop, on=["cod_mun", "ano_epi"], how="left")

    print("Juntando PIB...")
    pib = pd.read_parquet(DIR_SOCIO / "pib_municipal_anual.parquet")
    pib = pib[["cod_mun", "ano", "pib_mil_reais"]].rename(columns={"ano": "ano_epi"})
    base = base.merge(pib, on=["cod_mun", "ano_epi"], how="left")

    print("Juntando IDHM/Gini...")
    idhm_gini = interpolar_idhm_gini().rename(columns={"ano": "ano_epi"})
    base = base.merge(idhm_gini, on=["cod_mun", "ano_epi"], how="left")
    del idhm_gini; gc.collect()

    print("Juntando densidade...")
    dens = pd.read_parquet(DIR_SOCIO / "densidade_demografica.parquet")
    dens = dens[["cod_mun", "ano", "area_km2", "densidade_hab_km2"]].rename(columns={"ano": "ano_epi"})
    base = base.merge(dens, on=["cod_mun", "ano_epi"], how="left")

    print("Juntando UF/região...")
    uf = pd.read_parquet(DIR_SOCIO / "municipio_uf_regiao.parquet")
    uf_cols = [
        "cod_mun", "nome_municipio", "uf_sigla", "uf_nome",
        "regiao_sigla", "regiao_nome",
        "cod_mesorregiao", "nome_mesorregiao",
        "cod_microrregiao", "nome_microrregiao",
    ]
    uf_cols = [c for c in uf_cols if c in uf.columns]
    base = base.merge(uf[uf_cols], on="cod_mun", how="left")

    print("\nCalculando derivadas...")
    pop_float = base["populacao_total"].astype("float64")  # NaN onde era pd.NA
    pop_mask = pop_float.fillna(0) > 0

    base["incidencia_100k"] = np.where(
        pop_mask,
        base["casos_confirmados"].astype("float64") / pop_float * 100000,
        np.nan,
    )
    base["pib_per_capita"] = np.where(
        pop_mask,
        (base["pib_mil_reais"].astype("float64") * 1000) / pop_float,
        np.nan,
    )

    base = base.sort_values(["cod_mun", "ano_epi", "sem_epi"]).reset_index(drop=True)

    print(f"\n=== BASE FINAL ===")
    print(f"Shape: {base.shape}")
    print(f"Municípios: {base['cod_mun'].nunique():,}")
    print(f"Anos: {sorted(base['ano_epi'].dropna().unique())}")
    print(f"Semanas: {base['sem_epi'].min()} a {base['sem_epi'].max()}")
    print(f"Registros com casos > 0: {(base['casos_confirmados'] > 0).sum():,}")
    print(f"Total casos confirmados: {base['casos_confirmados'].sum():,}")

    print(f"\nCompletude por bloco:")
    for prefixo, desc in [
        ("casos_", "SINAN"), ("tmax_", "Clima (tmax)"),
        ("pr_sum", "Clima (chuva)"), ("populacao_total", "População"),
        ("pib_mil_reais", "PIB"), ("idhm", "IDHM"),
        ("gini", "Gini"), ("densidade_hab_km2", "Densidade"),
        ("uf_sigla", "UF"),
    ]:
        cols_match = [c for c in base.columns if c.startswith(prefixo)]
        if cols_match:
            pct = (1 - base[cols_match[0]].isna().mean()) * 100
            print(f"  {desc:20s}: {pct:.1f}%")

    print(f"\nSalvando em {ARQ_SAIDA.name} ...")
    base.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"  ✓ {len(base):,} registros | "
          f"{ARQ_SAIDA.stat().st_size / 1024**2:.1f} MB")

if __name__ == "__main__":
    main()