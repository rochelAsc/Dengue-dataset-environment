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
Adiciona UF, região, mesorregião e microrregião a cada município do IBGE.
"""

import requests
import pandas as pd
DIR_SOCIO = BASE_DIR / 'raw' / 'socio'
ARQ_SAIDA = DIR_SOCIO / "municipio_uf_regiao.parquet"

print("Baixando estrutura territorial do IBGE...")
url = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
resp = requests.get(url, timeout=120)
resp.raise_for_status()
municipios = resp.json()
print(f"  {len(municipios):,} municípios retornados")

registros = []
for m in municipios:
    try:
        microrregiao = m.get("microrregiao") or {}
        mesorregiao = microrregiao.get("mesorregiao") or {}
        uf = mesorregiao.get("UF") or {}
        regiao = uf.get("regiao") or {}

        registros.append({
            "cod_mun": str(m["id"]).zfill(7),
            "nome_municipio": m["nome"],
            "cod_uf": str(uf.get("id", "")).zfill(2),
            "uf_sigla": uf.get("sigla"),
            "uf_nome": uf.get("nome"),
            "cod_regiao": str(regiao.get("id", "")),
            "regiao_sigla": regiao.get("sigla"),
            "regiao_nome": regiao.get("nome"),
            "cod_mesorregiao": str(mesorregiao.get("id", "")),
            "nome_mesorregiao": mesorregiao.get("nome"),
            "cod_microrregiao": str(microrregiao.get("id", "")),
            "nome_microrregiao": microrregiao.get("nome"),
        })
    except (KeyError, TypeError) as e:
        print(f"  ⚠ Falha em {m.get('id')}: {e}")
        continue

df = pd.DataFrame(registros)
df = df.sort_values("cod_mun").reset_index(drop=True)

print(f"\n✓ Shape: {df.shape}")
print(f"  UFs: {df['uf_sigla'].nunique()}")
print(f"  Regiões: {df['regiao_sigla'].nunique()}")
print(f"  Municípios sem UF: {df['uf_sigla'].isna().sum()}")

print("\nDistribuição por região:")
print(df.groupby("regiao_sigla").size().to_string())

print("\nAmostra:")
print(df[["cod_mun", "nome_municipio", "uf_sigla", "regiao_sigla",
          "nome_mesorregiao"]].head(5).to_string(index=False))

df.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
print(f"\n✓ Salvo em: {ARQ_SAIDA}")