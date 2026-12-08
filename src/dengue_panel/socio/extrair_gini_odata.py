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
Baixa Gini municipal via API OData do Ipeadata.
Busca a série no catálogo e baixa no mesmo formato do IDHM.
"""

import requests
import pandas as pd
DIR_DADOS = BASE_DIR / 'raw' / 'socio'
ARQ_SAIDA = DIR_DADOS / "gini_municipal.parquet"

BASE_URL = "http://www.ipeadata.gov.br/api/odata4"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept": "application/json",
}

def encontrar_serie_gini():
    """Busca no catálogo a série de Gini municipal."""
    print("Consultando catálogo...")
    resp = requests.get(f"{BASE_URL}/Metadados", headers=HEADERS, timeout=120)
    resp.raise_for_status()
    meta = resp.json()["value"]

    # Candidatas: nome contém GINI, código começa com ADH_GINI ou similar
    candidatas = []
    for m in meta:
        cod = (m.get("SERCODIGO") or "").upper()
        nome = (m.get("SERNOME") or "").upper()
        if ("GINI" in cod or "GINI" in nome) and ("ADH" in cod or "MUNIC" in nome):
            candidatas.append(m)

    print(f"  Séries candidatas: {len(candidatas)}")
    for c in candidatas:
        print(f"    {c['SERCODIGO']} — {c['SERNOME']}")

    # Prioriza as que parecem ser gerais (não por sexo/raça/urbano)
    for c in candidatas:
        cod = c["SERCODIGO"].upper()
        if cod in ("ADH_GINI", "ADH_GINI_G"):
            return cod
    # Se não encontrar, retorna a primeira
    return candidatas[0]["SERCODIGO"] if candidatas else None

def baixar_serie(serid):
    """Baixa todos os valores da série com paginação."""
    url = f"{BASE_URL}/ValoresSerie(SERCODIGO='{serid}')"
    print(f"\n→ Baixando {serid} ...")

    todos = []
    next_url = url
    while next_url:
        resp = requests.get(next_url, headers=HEADERS, timeout=300)
        resp.raise_for_status()
        data = resp.json()
        todos.extend(data.get("value", []))
        next_url = data.get("@odata.nextLink")

    print(f"  Total: {len(todos):,} registros")
    if not todos:
        return None

    df = pd.DataFrame(todos)
    print(f"  Colunas: {df.columns.tolist()}")

    df = df.rename(columns={
        "TERCODIGO": "cod_mun",
        "VALVALOR": "gini",
        "VALDATA": "data",
        "NIVNOME": "nivel",
    })

    if "nivel" in df.columns:
        antes = len(df)
        df = df[df["nivel"].str.upper().str.contains("MUNIC", na=False)]
        print(f"  Municípios: {len(df):,} (de {antes:,})")

    df["cod_mun"] = df["cod_mun"].astype(str).str.replace(r"\D", "", regex=True).str.zfill(7)
    df["ano"] = pd.to_datetime(df["data"], errors="coerce").dt.year
    df["gini"] = pd.to_numeric(df["gini"], errors="coerce")
    df = df.dropna(subset=["cod_mun", "ano", "gini"])
    df = df[df["cod_mun"].str.len() == 7]
    df = df.drop_duplicates(subset=["cod_mun", "ano"])
    df = df.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

    return df[["cod_mun", "ano", "gini"]]

def main():
    serid = encontrar_serie_gini()
    if serid is None:
        print("❌ Nenhuma série de Gini encontrada.")
        return

    df = baixar_serie(serid)
    if df is None or df.empty:
        return

    print(f"\n✓ Shape final: {df.shape}")
    print(f"  Municípios: {df['cod_mun'].nunique():,}")
    print(f"  Anos: {sorted(df['ano'].unique())}")
    print(f"  Gini: min={df['gini'].min():.3f}, max={df['gini'].max():.3f}, "
          f"mediana={df['gini'].median():.3f}")

    df.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"\n✓ Salvo em: {ARQ_SAIDA}")

if __name__ == "__main__":
    main()