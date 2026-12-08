"""
Interpola IDHM, Gini e renda para todos os anos entre 1991 e 2010.
Para anos > 2010, mantém o valor de 2010 (último censo disponível no Atlas 2013).
"""

import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]  # was data root; now use dengue_panel.paths

DIR_DADOS = BASE_DIR / 'raw/socio'
ARQ_ATLAS = DIR_DADOS / "atlas_socioeconomico.parquet"
ARQ_SAIDA = DIR_DADOS / "atlas_interpolado.parquet"

# Variáveis a interpolar (nomes padronizados do script 1)
VARS_INTERPOLAR = ["idhm", "idhm_r", "idhm_l", "idhm_e", "gini", "rdpc"]

def main():
    if not ARQ_ATLAS.exists():
        print(f"✗ {ARQ_ATLAS} não encontrado. Rode extrair_atlas.py primeiro.")
        return

    df = pd.read_parquet(ARQ_ATLAS)
    if "ano" not in df.columns:
        print("✗ Coluna 'ano' não encontrada.")
        return

    # Garante que cod_mun é string de 7 dígitos
    df["cod_mun"] = df["cod_mun"].astype(str).str.zfill(7)

    # Filtra apenas colunas que existem
    vars_presentes = [v for v in VARS_INTERPOLAR if v in df.columns]
    if not vars_presentes:
        print(f"⚠ Nenhuma das variáveis {VARS_INTERPOLAR} encontrada.")
        print(f"  Colunas disponíveis: {df.columns.tolist()}")
        return

    # Cria grade completa de município × ano (1991 a 2025)
    anos = list(range(1991, 2026))
    muns = df["cod_mun"].unique()
    grade = pd.MultiIndex.from_product([muns, anos], names=["cod_mun", "ano"]).to_frame(index=False)

    # Junta com os dados originais
    base = grade.merge(df[["cod_mun", "ano"] + vars_presentes], on=["cod_mun", "ano"], how="left")
    base = base.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

    # Interpola linearmente por município
    print(f"Interpolando {len(vars_presentes)} variáveis...")
    for var in vars_presentes:
        # Interpola entre pontos conhecidos
        base[var] = base.groupby("cod_mun")[var].transform(
            lambda s: s.interpolate(method="linear", limit_direction="both")
        )
        # Para anos > 2010, forward-fill (mantém último valor)
        base[var] = base.groupby("cod_mun")[var].transform(
            lambda s: s.ffill().bfill()
        )

    print(f"Salvando em {ARQ_SAIDA.name} ...")
    base.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"  ✓ {len(base):,} registros | {base['cod_mun'].nunique()} municípios")
    print(f"  Anos: {sorted(base['ano'].unique())}")

if __name__ == "__main__":
    main()