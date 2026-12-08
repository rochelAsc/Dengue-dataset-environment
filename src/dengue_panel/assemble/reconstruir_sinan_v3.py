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
Reconstrução FINAL do SINAN agregado.
- cod_mun: mapa 6→7 dígitos
- sem_not: detecta YYYYWW vs WWYYYY
- classificação: correta por período (1-4 para antigo, 10-13 para novo)
"""

import gc
import requests
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
ARQ_SINAN = BASE_DIR / "raw/dengue" / "sinan_dengue_2000_2025_harmonizado.parquet"
ARQ_AGG = BASE_DIR / "interim" / "sinan_semanal_agregado.parquet"
CHUNK = 500_000

print("Baixando lista de municípios...")
resp = requests.get(
    "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
    timeout=120,
)
muns_oficiais = {str(m["id"]).zfill(7) for m in resp.json()}
mapa_6_para_7 = {}
for c7 in muns_oficiais:
    c6 = c7[:6]
    if c6 not in mapa_6_para_7:
        mapa_6_para_7[c6] = c7
print(f"  {len(muns_oficiais):,} municípios oficiais")

def corrigir_cod_mun(serie):
    s = serie.astype(str).str.strip().str.replace(r"\D", "", regex=True)
    valido_7 = s.isin(muns_oficiais)
    seis = s.str.len() == 6
    mapeado = s.map(mapa_6_para_7)
    sete_invalido = (s.str.len() == 7) & (~valido_7)
    sem_zero = s.where(sete_invalido).str.lstrip("0")
    mapeado_2 = sem_zero.where(sem_zero.str.len() == 6).map(mapa_6_para_7)
    resultado = pd.Series(np.nan, index=s.index, dtype=object)
    resultado[valido_7] = s[valido_7]
    resultado[seis & mapeado.notna()] = mapeado[seis & mapeado.notna()]
    resultado[sete_invalido & mapeado_2.notna()] = mapeado_2[sete_invalido & mapeado_2.notna()]
    return resultado

def corrigir_sem_not(serie):
    s = serie.astype(str).str.strip().str.replace(r"\D", "", regex=True)
    n = len(s)
    ano = np.full(n, np.nan)
    sem = np.full(n, np.nan)

    mask6 = s.str.len() == 6
    if mask6.any():
        s6 = s[mask6]
        a1 = pd.to_numeric(s6.str[:4], errors="coerce").values
        w1 = pd.to_numeric(s6.str[4:], errors="coerce").values
        w2 = pd.to_numeric(s6.str[:2], errors="coerce").values
        a2 = pd.to_numeric(s6.str[2:], errors="coerce").values
        f1_ok = (a1 >= 2000) & (a1 <= 2025) & (w1 >= 1) & (w1 <= 53)
        f2_ok = (w2 >= 1) & (w2 <= 53) & (a2 >= 2000) & (a2 <= 2025)
        idx = np.where(mask6)[0]
        usar_f1 = f1_ok
        usar_f2 = (~f1_ok) & f2_ok
        ano[idx[usar_f1]] = a1[usar_f1]
        sem[idx[usar_f1]] = w1[usar_f1]
        ano[idx[usar_f2]] = a2[usar_f2]
        sem[idx[usar_f2]] = w2[usar_f2]

    mask4 = s.str.len() == 4
    if mask4.any():
        s4 = s[mask4]
        yy = pd.to_numeric(s4.str[:2], errors="coerce").values
        ww = pd.to_numeric(s4.str[2:], errors="coerce").values
        ok = (yy >= 0) & (yy <= 25) & (ww >= 1) & (ww <= 53)
        idx = np.where(mask4)[0]
        ano[idx[ok]] = 2000 + yy[ok]
        sem[idx[ok]] = ww[ok]

    return pd.array(ano, dtype="Int32"), pd.array(sem, dtype="Int32")

def classificar_por_periodo(df):
    """
    1-4 = confirmado (2000-2013)
    10-13 = confirmado (2014+)
    5 = descartado (todos)
    """
    ano = df["ano_arquivo"].astype("Int32")
    resultado = pd.Series("Ignorado", index=df.index, dtype=object)

    # 2000-2006: con_classi
    if "con_classi" in df.columns:
        cc = df["con_classi"].astype(str).str.strip()
        mask_p1 = (ano >= 2000) & (ano <= 2006)
        resultado.loc[mask_p1 & cc.isin(["1", "2", "3", "4"])] = "Confirmado"
        resultado.loc[mask_p1 & (cc == "5")] = "Descartado"

    # 2007-2013: classi_fin (códigos antigos)
    if "classi_fin" in df.columns:
        cf = df["classi_fin"].astype(str).str.strip()
        mask_p2 = (ano >= 2007) & (ano <= 2013)
        resultado.loc[mask_p2 & cf.isin(["1", "2", "3", "4"])] = "Confirmado"
        resultado.loc[mask_p2 & (cf == "5")] = "Descartado"

        # 2014+: classi_fin (códigos novos)
        mask_p3 = ano >= 2014
        resultado.loc[mask_p3 & cf.isin(["10", "11", "12", "13"])] = "Confirmado"
        resultado.loc[mask_p3 & (cf == "5")] = "Descartado"

    return resultado

print("\nProcessando SINAN em chunks...")
cols = [
    "id_municip", "sem_not", "ano_arquivo",
    "con_classi", "classi_fin",
    "evolucao_padrao", "con_evoluc", "evolucao",
    "hospitalizado", "sexo", "faixa_etaria",
]

pf = pq.ParquetFile(ARQ_SINAN)
total = pf.metadata.num_rows
print(f"  Total: {total:,}")

frames = []
for i, batch in enumerate(pf.iter_batches(batch_size=CHUNK, columns=cols)):
    df = batch.to_pandas()

    df["cod_mun"] = corrigir_cod_mun(df["id_municip"])
    ano, sem = corrigir_sem_not(df["sem_not"])
    df["ano_epi"] = ano
    df["sem_epi"] = sem
    df["classificacao_final"] = classificar_por_periodo(df)

    mask_ok = (
        df["cod_mun"].notna() &
        df["ano_epi"].notna() &
        df["sem_epi"].notna()
    )
    df = df[mask_ok].copy()

    if len(df) > 0:
        frames.append(df[[
            "cod_mun", "ano_epi", "sem_epi",
            "classificacao_final", "evolucao_padrao",
            "hospitalizado", "sexo", "faixa_etaria",
        ]])

    if (i + 1) % 10 == 0:
        print(f"    Chunk {i+1}: {sum(len(f) for f in frames):,}")
    gc.collect()

df_all = pd.concat(frames, ignore_index=True)
del frames; gc.collect()
print(f"\n  Válidos: {len(df_all):,}")

print("\nAgregando...")
grp = df_all.groupby(["cod_mun", "ano_epi", "sem_epi"], observed=True)
agg = grp.agg(
    casos_notificados=("classificacao_final", "size"),
    casos_confirmados=("classificacao_final", lambda x: (x == "Confirmado").sum()),
    casos_descartados=("classificacao_final", lambda x: (x == "Descartado").sum()),
    obitos_dengue=("evolucao_padrao", lambda x: (x == "Obito por dengue").sum()),
    obitos_outras=("evolucao_padrao", lambda x: (x == "Obito por outras causas").sum()),
    hospitalizados=("hospitalizado", "sum"),
).reset_index()

agg_sexo = (
    df_all.groupby(["cod_mun", "ano_epi", "sem_epi", "sexo"], observed=True)
    .size().unstack(fill_value=0)
)
agg_sexo.columns = [f"casos_sexo_{str(c)[:3].lower()}" for c in agg_sexo.columns]
agg_sexo = agg_sexo.reset_index()
agg = agg.merge(agg_sexo, on=["cod_mun", "ano_epi", "sem_epi"], how="left")

agg_faixa = (
    df_all.groupby(["cod_mun", "ano_epi", "sem_epi", "faixa_etaria"], observed=True)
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

print("\n" + "=" * 60)
print("VALIDAÇÃO FINAL")
print("=" * 60)
print(f"Shape: {agg.shape}")
print(f"Municípios: {agg['cod_mun'].nunique():,}")
print(f"ano_epi: {agg['ano_epi'].min()} a {agg['ano_epi'].max()}")
print(f"sem_epi: {agg['sem_epi'].min()} a {agg['sem_epi'].max()}")
print(f"Total notificados: {agg['casos_notificados'].sum():,}")
print(f"Total confirmados: {agg['casos_confirmados'].sum():,}")
print(f"Total descartados: {agg['casos_descartados'].sum():,}")
print(f"Total óbitos: {agg['obitos_dengue'].sum():,}")

print("\nConfirmados por ano:")
for ano, v in agg.groupby("ano_epi")["casos_confirmados"].sum().items():
    print(f"  {ano}: {v:>10,}")

inv = set(agg["cod_mun"].unique()) - muns_oficiais
print(f"\nMunicípios inválidos: {len(inv)}")

agg.to_parquet(ARQ_AGG, index=False, compression="snappy")
print(f"\n✓ Cache reconstruído")