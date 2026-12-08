"""
Reconstrói o SINAN agregado corrigindo os dois bugs:
1. cod_mun: mapeia códigos de 6 dígitos para 7 dígitos via lista oficial IBGE
2. sem_not: detecta formato YYYYWW vs WWYYYY e recalcula ano_epi / sem_epi
"""

import gc
import requests
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]  # was data root; now use dengue_panel.paths  # data root (script lives in _superseded/)
ARQ_SINAN = BASE / "DATASET DENGUE" / "sinan_dengue_2000_2025_harmonizado.parquet"
ARQ_AGG = BASE / "sinan_semanal_agregado.parquet"

CHUNK = 500_000

# ─── Lista oficial de municípios do IBGE ───────────────────────
print("Baixando lista oficial de municípios...")
resp = requests.get(
    "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
    timeout=120,
)
muns_oficiais = {str(m["id"]).zfill(7) for m in resp.json()}
print(f"  {len(muns_oficiais):,} municípios oficiais")

# Mapa: codigo de 6 digitos -> codigo de 7 (primeiros 6 chars do codigo de 7)
mapa_6_para_7 = {}
for c7 in muns_oficiais:
    c6 = c7[:6]
    if c6 not in mapa_6_para_7:
        mapa_6_para_7[c6] = c7
print(f"  Mapa 6->7: {len(mapa_6_para_7):,} entradas")

def corrigir_cod_mun(serie):
    """Mapeia cod_mun para código IBGE de 7 dígitos válido."""
    s = serie.astype(str).str.strip().str.replace(r"\D", "", regex=True)

    # Caso 1: já é 7 dígitos e válido
    valido_7 = s.isin(muns_oficiais)

    # Caso 2: 6 dígitos → mapear para 7
    seis = s.str.len() == 6
    mapeado = s.map(mapa_6_para_7)

    # Caso 3: 7 dígitos mas não válido → tentar remover zero à esquerda
    sete_invalido = (s.str.len() == 7) & (~valido_7)
    sem_zero = s.where(sete_invalido).str.lstrip("0")
    mapeado_2 = sem_zero.where(sem_zero.str.len() == 6).map(mapa_6_para_7)

    # Resultado final
    resultado = pd.Series(np.nan, index=s.index, dtype=object)
    resultado[valido_7] = s[valido_7]
    resultado[seis & mapeado.notna()] = mapeado[seis & mapeado.notna()]
    resultado[sete_invalido & mapeado_2.notna()] = mapeado_2[sete_invalido & mapeado_2.notna()]

    return resultado

def corrigir_sem_not(serie):
    """
    Retorna (ano_epi, sem_epi) interpretando o formato correto.

    Formatos possíveis:
    - YYYYWW (6 dígitos, ano primeiro): ex '202410' = ano 2024, sem 10
    - WWYYYY (6 dígitos, semana primeiro): ex '492000' = sem 49, ano 2000
    - YYWW (4 dígitos): ex '0201' = 2002, sem 01
    - Outros: NaN
    """
    s = serie.astype(str).str.strip().str.replace(r"\D", "", regex=True)
    n = len(s)
    ano = np.full(n, np.nan)
    sem = np.full(n, np.nan)

    # Caso 6 dígitos
    mask6 = s.str.len() == 6
    if mask6.any():
        s6 = s[mask6]
        a1 = pd.to_numeric(s6.str[:4], errors="coerce").values  # YYYY
        w1 = pd.to_numeric(s6.str[4:], errors="coerce").values  # WW
        w2 = pd.to_numeric(s6.str[:2], errors="coerce").values  # WW
        a2 = pd.to_numeric(s6.str[2:], errors="coerce").values  # YYYY

        # Formato YYYYWW: ano em [2000,2025] e sem em [1,53]
        f1_ok = (a1 >= 2000) & (a1 <= 2025) & (w1 >= 1) & (w1 <= 53)
        # Formato WWYYYY: sem em [1,53] e ano em [2000,2025]
        f2_ok = (w2 >= 1) & (w2 <= 53) & (a2 >= 2000) & (a2 <= 2025)

        idx = np.where(mask6)[0]
        # Prioriza YYYYWW quando ambos são válidos (raro)
        usar_f1 = f1_ok
        usar_f2 = (~f1_ok) & f2_ok

        ano[idx[usar_f1]] = a1[usar_f1]
        sem[idx[usar_f1]] = w1[usar_f1]
        ano[idx[usar_f2]] = a2[usar_f2]
        sem[idx[usar_f2]] = w2[usar_f2]

    # Caso 4 dígitos (YYWW)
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

# ─── Processa o SINAN em chunks ────────────────────────────────
print("\nProcessando SINAN em chunks...")
cols = [
    "id_municip", "sem_not",
    "classificacao_final", "evolucao_padrao",
    "hospitalizado", "sexo", "faixa_etaria",
]

pf = pq.ParquetFile(ARQ_SINAN)
total_bruto = pf.metadata.num_rows
print(f"  Total bruto: {total_bruto:,}")

frames = []
for i, batch in enumerate(pf.iter_batches(batch_size=CHUNK, columns=cols)):
    df = batch.to_pandas()

    # Corrige cod_mun
    df["cod_mun"] = corrigir_cod_mun(df["id_municip"])

    # Corrige sem_not
    ano, sem = corrigir_sem_not(df["sem_not"])
    df["ano_epi"] = ano
    df["sem_epi"] = sem

    # Filtra inválidos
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
        print(f"    Chunk {i+1}: {sum(len(f) for f in frames):,} válidos até agora")
    gc.collect()

df_all = pd.concat(frames, ignore_index=True)
del frames; gc.collect()
print(f"\n  Válidos após correção: {len(df_all):,} "
      f"({len(df_all)/total_bruto*100:.2f}% do bruto)")

# Diagnóstico
print(f"\n  cod_mun válidos: {df_all['cod_mun'].nunique():,}")
print(f"  ano_epi: {df_all['ano_epi'].min()} a {df_all['ano_epi'].max()}")
print(f"  sem_epi: {df_all['sem_epi'].min()} a {df_all['sem_epi'].max()}")

# ─── Agrega ───────────────────────────────────────────────────
print("\nAgregando por município × semana...")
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

# ─── Validação ────────────────────────────────────────────────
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

# Distribuição de casos por ano
print("\nCasos confirmados por ano:")
por_ano = agg.groupby("ano_epi")["casos_confirmados"].sum()
for ano, v in por_ano.items():
    print(f"  {ano}: {v:>10,}")

# Checa municípios inválidos remanescentes
inv = set(agg["cod_mun"].unique()) - muns_oficiais
print(f"\nMunicípios inválidos remanescentes: {len(inv)}")

agg.to_parquet(ARQ_AGG, index=False, compression="snappy")
print(f"\n✓ Cache reconstruído: {ARQ_AGG.name}")