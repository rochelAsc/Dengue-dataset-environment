"""
Diagnostica o SINAN original e reconstrói o sinan_semanal_agregado.parquet
com validação estrita de ano_epi e sem_epi.
"""

import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # was data root; now use dengue_panel.paths  # data root (script lives in _superseded/)
ARQ_SINAN_AGG = BASE / "sinan_semanal_agregado.parquet"
ARQ_SINAN = BASE / "DATASET DENGUE" / "sinan_dengue_2000_2025_harmonizado.parquet"

# ─── 1. Diagnóstico do cache existente ───
if ARQ_SINAN_AGG.exists():
    print("=" * 60)
    print("DIAGNÓSTICO DO CACHE EXISTENTE")
    print("=" * 60)
    agg_old = pd.read_parquet(ARQ_SINAN_AGG)
    print(f"Shape: {agg_old.shape}")
    print(f"ano_epi range: {agg_old['ano_epi'].min()} a {agg_old['ano_epi'].max()}")
    print(f"sem_epi range: {agg_old['sem_epi'].min()} a {agg_old['sem_epi'].max()}")
    print(f"ano_epi inválidos (< 1999 | > 2030): "
          f"{((agg_old['ano_epi'] < 1999) | (agg_old['ano_epi'] > 2030)).sum():,}")
    print(f"sem_epi inválidos (< 1 | > 53): "
          f"{((agg_old['sem_epi'] < 1) | (agg_old['sem_epi'] > 53)).sum():,}")
    print(f"casos_confirmados total: {agg_old['casos_confirmados'].sum():,}")
    print(f"\nAmostra dos valores inválidos de ano_epi:")
    invalidos = sorted(agg_old.loc[
        (agg_old['ano_epi'] < 1999) | (agg_old['ano_epi'] > 2030), 'ano_epi'
    ].unique())[:20]
    print(f"  {invalidos}")
    print(f"\nAmostra dos valores inválidos de sem_epi:")
    invalidos_sem = sorted(agg_old.loc[
        (agg_old['sem_epi'] < 1) | (agg_old['sem_epi'] > 53), 'sem_epi'
    ].unique())[:20]
    print(f"  {invalidos_sem}")
    del agg_old

# ─── 2. Diagnóstico do SINAN bruto ───
print("\n" + "=" * 60)
print("DIAGNÓSTICO DO SINAN BRUTO")
print("=" * 60)

cols = [
    "cod_mun", "ano_epi", "sem_epi",
    "classificacao_final", "evolucao_padrao",
    "hospitalizado", "sexo", "faixa_etaria",
]
df = pd.read_parquet(ARQ_SINAN, columns=cols)
print(f"SINAN bruto: {len(df):,}")
print(f"ano_epi: min={df['ano_epi'].min()} max={df['ano_epi'].max()} "
      f"NaN={df['ano_epi'].isna().sum():,}")
print(f"sem_epi: min={df['sem_epi'].min()} max={df['sem_epi'].max()} "
      f"NaN={df['sem_epi'].isna().sum():,}")

mask_ano = (df["ano_epi"] < 1999) | (df["ano_epi"] > 2030) | df["ano_epi"].isna()
mask_sem = (df["sem_epi"] < 1) | (df["sem_epi"] > 53) | df["sem_epi"].isna()
print(f"\nRegistros com ano_epi inválido: {mask_ano.sum():,}")
print(f"Registros com sem_epi inválido: {mask_sem.sum():,}")

print(f"\nTop 10 ano_epi inválidos mais frequentes:")
print(df.loc[mask_ano, "ano_epi"].value_counts().head(10).to_string())
print(f"\nTop 10 sem_epi inválidos mais frequentes:")
print(df.loc[mask_sem, "sem_epi"].value_counts().head(10).to_string())

# ─── 3. Reconstrói com filtro ───
print("\n" + "=" * 60)
print("RECONSTRUINDO SINAN AGREGADO COM VALIDAÇÃO")
print("=" * 60)

df = df.dropna(subset=["cod_mun", "ano_epi", "sem_epi"]).copy()
df["cod_mun"] = df["cod_mun"].astype(str).str.zfill(7)
df["ano_epi"] = df["ano_epi"].astype("Int32")
df["sem_epi"] = df["sem_epi"].astype("Int32")

mask_valida = (
    (df["ano_epi"] >= 1999) & (df["ano_epi"] <= 2030) &
    (df["sem_epi"] >= 1) & (df["sem_epi"] <= 53)
)
n_removidos = (~mask_valida).sum()
print(f"Registros removidos (fora de 1999-2030 / 1-53): {n_removidos:,}")
df = df[mask_valida].copy()
print(f"SINAN válido: {len(df):,}")

print("\nAgregando...")
grp = df.groupby(["cod_mun", "ano_epi", "sem_epi"], observed=True)
agg = grp.agg(
    casos_notificados=("classificacao_final", "size"),
    casos_confirmados=("classificacao_final", lambda x: (x == "Confirmado").sum()),
    casos_descartados=("classificacao_final", lambda x: (x == "Descartado").sum()),
    obitos_dengue=("evolucao_padrao", lambda x: (x == "Obito por dengue").sum()),
    obitos_outras=("evolucao_padrao", lambda x: (x == "Obito por outras causas").sum()),
    hospitalizados=("hospitalizado", "sum"),
).reset_index()

print("Breakdowns...")
agg_sexo = (
    df.groupby(["cod_mun", "ano_epi", "sem_epi", "sexo"], observed=True)
    .size().unstack(fill_value=0)
)
agg_sexo.columns = [f"casos_sexo_{str(c)[:3].lower()}" for c in agg_sexo.columns]
agg_sexo = agg_sexo.reset_index()
agg = agg.merge(agg_sexo, on=["cod_mun", "ano_epi", "sem_epi"], how="left")

agg_faixa = (
    df.groupby(["cod_mun", "ano_epi", "sem_epi", "faixa_etaria"], observed=True)
    .size().unstack(fill_value=0)
)
if "Ignorado" in agg_faixa.columns:
    agg_faixa = agg_faixa.drop(columns=["Ignorado"])
agg_faixa.columns = [
    "casos_idade_" + str(c).replace("-", "_").replace("<", "menor").replace("+", "mais")
    for c in agg_faixa.columns
]
agg_faixa = agg_faixa.reset_index()
agg = agg.merge(agg_faixa, on=["cod_mun", "ano_epi", "sem_epi"], how="left")

agg = agg.fillna(0)
for c in agg.columns:
    if c not in ["cod_mun", "ano_epi", "sem_epi"]:
        agg[c] = agg[c].astype("int32")

# ─── 4. Validação final ───
print("\n" + "=" * 60)
print("VALIDAÇÃO DO NOVO CACHE")
print("=" * 60)
print(f"Shape: {agg.shape}")
print(f"Municípios: {agg['cod_mun'].nunique():,}")
print(f"ano_epi: {agg['ano_epi'].min()} a {agg['ano_epi'].max()}")
print(f"sem_epi: {agg['sem_epi'].min()} a {agg['sem_epi'].max()}")
print(f"Total casos_confirmados: {agg['casos_confirmados'].sum():,}")
print(f"Total casos_notificados: {agg['casos_notificados'].sum():,}")

# Salva (sobrescreve)
agg.to_parquet(ARQ_SINAN_AGG, index=False, compression="snappy")
print(f"\n✓ Cache reconstruído: {ARQ_SINAN_AGG.name}")