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
Extrai PIB municipal da tabela 5938 do SIDRA (IBGE).
Série anual 2002–2021.
"""

import time
import requests
import pandas as pd
DIR_DADOS = BASE_DIR / 'raw' / 'socio'
DIR_DADOS.mkdir(parents=True, exist_ok=True)

ARQ_SAIDA = DIR_DADOS / "pib_municipal_anual.parquet"

ANOS = list(range(2002, 2022))  # 2002 a 2021

# Tabela 5938: PIB a preços correntes, impostos, valor adicionado
# Variável 37 = PIB a preços correntes
# Variável 513 = PIB per capita (se disponível na tabela)
URL_BASE = "https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/{ano}/variaveis/{var}?localidades=N6[all]"

def baixar_ano(ano, variavel=37):
    url = URL_BASE.format(ano=ano, var=variavel)
    try:
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        data = r.json()
        if not data or not data[0].get("resultados"):
            return None

        registros = []
        for resultado in data[0]["resultados"]:
            for serie in resultado["series"]:
                municipio = serie["localidade"]["id"]
                nome = serie["localidade"]["nome"]
                valor = serie["serie"].get(str(ano))
                if valor is not None and valor != "...":
                    registros.append({
                        "cod_mun": str(municipio).zfill(7),
                        "nome_municipio": nome,
                        "ano": ano,
                        "pib_mil_reais": float(valor.replace(".", "").replace(",", "."))
                        if isinstance(valor, str) else float(valor),
                    })
        return registros
    except Exception as e:
        print(f"  ✗ Ano {ano}, variável {variavel}: {e}")
        return None

def main():
    print("Baixando PIB municipal (tabela 5938, variável 37 = PIB a preços correntes)...")
    todos = []
    for ano in ANOS:
        print(f"  → {ano} ...", end=" ")
        regs = baixar_ano(ano, variavel=37)
        if regs:
            todos.extend(regs)
            print(f"✓ {len(regs)} municípios")
        else:
            print("✗ vazio")
        time.sleep(0.5)  # respeita o servidor

    if not todos:
        print("❌ Nenhum dado baixado.")
        return

    df = pd.DataFrame(todos)
    df["cod_mun"] = df["cod_mun"].astype(str).str.zfill(7)
    df = df.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

    print(f"\nSalvando em {ARQ_SAIDA.name} ...")
    df.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"  ✓ {len(df):,} registros | {df['cod_mun'].nunique()} municípios")
    print(f"  Anos: {sorted(df['ano'].unique())}")
    print(f"  PIB (R$ mil) — estatísticas: {df['pib_mil_reais'].describe().to_dict()}")

if __name__ == "__main__":
    main()