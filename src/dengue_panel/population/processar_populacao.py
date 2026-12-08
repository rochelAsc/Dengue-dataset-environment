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
Pipeline completo do Dataset População (POPSVS DATASUS 2000-2025).

Saídas:
1. pop_brasil_2000_2025.parquet          — base longa (cod_mun, ano, sexo, idade, pop)
2. pop_mun_ano.parquet                    — agregado por município × ano
3. pop_mun_ano_sexo.parquet               — agregado por município × ano × sexo
4. pop_mun_ano_faixa.parquet              — agregado por município × ano × faixa_etaria
                                            (faixas compatíveis com o SINAN)
"""

import gc
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
DIR_EXTRAIDOS = RAW_POPULATION / "dados_populacao_extraidos"
DIR_PARQUET = RAW_POPULATION / "dados_populacao_parquet"
DIR_PARQUET.mkdir(exist_ok=True)

ANOS = list(range(2000, 2026))

# ─── Mapeamento de IDADE → faixa etária compatível com SINAN ───
FAIXAS = [
    ("<1",      range(0, 1)),      # 000
    ("1-4",     range(1, 5)),      # 001-004
    ("5-9",     range(5, 10)),     # 005-009
    ("10-14",   range(10, 15)),    # 010-014
    ("15-19",   range(15, 20)),    # 015-019
    ("20-29",   range(20, 30)),
    ("30-39",   range(30, 40)),
    ("40-49",   range(40, 50)),
    ("50-59",   range(50, 60)),
    ("60-69",   range(60, 70)),
    ("70-79",   range(70, 80)),
    ("80+",     range(80, 200)),   # 080+
]

def idade_para_faixa(idade_int):
    for nome, faixa in FAIXAS:
        if idade_int in faixa:
            return nome
    return "Ignorado"

def encontrar_dbf(ano):
    pasta = DIR_EXTRAIDOS / str(ano)
    for ext in ("*.dbf", "*.DBF"):
        arquivos = list(pasta.glob(ext))
        if arquivos:
            return arquivos[0]
    return None

def processar_ano(ano):
    caminho = encontrar_dbf(ano)
    if caminho is None:
        print(f"  ⚠ Ano {ano}: DBF não encontrado")
        return None

    print(f"  → Lendo {caminho.name} ...")
    df = pd.read_csv(
        caminho,
        sep=",",
        encoding="iso-8859-1",
        dtype=str,
    ) if False else None  # placeholder

    # Usa dbfread via pandas não funciona direto; usar dbfread
    from dbfread import DBF
    tabela = DBF(str(caminho), encoding="iso-8859-1", load=True,
                 ignore_missing_memofile=True)
    df = pd.DataFrame(iter(tabela))
    df.columns = [c.lower() for c in df.columns]

    # Normaliza tipos
    df["cod_mun"] = df["cod_mun"].astype(str).str.strip().str.zfill(7)
    df["ano"] = pd.to_numeric(df["ano"], errors="coerce").astype("Int32")
    df["sexo"] = pd.to_numeric(df["sexo"], errors="coerce").astype("Int8")
    df["idade"] = pd.to_numeric(df["idade"], errors="coerce").astype("Int16")
    df["pop"] = pd.to_numeric(df["pop"], errors="coerce").astype("Int64")

    # Sexo legível
    df["sexo_label"] = df["sexo"].map({1: "Masculino", 2: "Feminino"}).fillna("Ignorado")

    # Faixa etária
    df["faixa_etaria"] = df["idade"].apply(
        lambda x: idade_para_faixa(int(x)) if pd.notna(x) else "Ignorado"
    )

    print(f"    ✓ {len(df):,} registros")
    return df

def main():
    # ── 1. Processa cada ano ────────────────────────────────────
    print("Processando DBFs anuais...\n")
    frames = []
    for ano in ANOS:
        df = processar_ano(ano)
        if df is not None:
            frames.append(df)
        gc.collect()

    if not frames:
        print("❌ Nenhum dado carregado.")
        return

    base = pd.concat(frames, ignore_index=True, sort=False)
    print(f"\nTotal consolidado: {len(base):,} registros\n")
    del frames
    gc.collect()

    # ── 2. Salva base longa completa ────────────────────────────
    caminho_base = DIR_PARQUET / "pop_brasil_2000_2025.parquet"
    print(f"Salvando base longa em {caminho_base.name} ...")
    base.to_parquet(caminho_base, index=False, compression="snappy")
    print(f"  ✓ {caminho_base.stat().st_size / (1024**2):.1f} MB")

    # ── 3. Agregado por município × ano ─────────────────────────
    print("\nGerando agregados...")
    pop_mun_ano = (
        base.groupby(["cod_mun", "ano"], as_index=False)["pop"]
        .sum()
        .rename(columns={"pop": "populacao_total"})
    )
    caminho_mun = DIR_PARQUET / "pop_mun_ano.parquet"
    pop_mun_ano.to_parquet(caminho_mun, index=False, compression="snappy")
    print(f"  ✓ {caminho_mun.name}: {len(pop_mun_ano):,} linhas")

    # ── 4. Agregado por município × ano × sexo ──────────────────
    pop_mun_ano_sexo = (
        base.groupby(["cod_mun", "ano", "sexo", "sexo_label"], as_index=False)["pop"]
        .sum()
        .rename(columns={"pop": "populacao"})
    )
    caminho_sexo = DIR_PARQUET / "pop_mun_ano_sexo.parquet"
    pop_mun_ano_sexo.to_parquet(caminho_sexo, index=False, compression="snappy")
    print(f"  ✓ {caminho_sexo.name}: {len(pop_mun_ano_sexo):,} linhas")

    # ── 5. Agregado por município × ano × faixa etária ──────────
    pop_mun_ano_faixa = (
        base.groupby(["cod_mun", "ano", "faixa_etaria"], as_index=False)["pop"]
        .sum()
        .rename(columns={"pop": "populacao"})
    )
    caminho_faixa = DIR_PARQUET / "pop_mun_ano_faixa.parquet"
    pop_mun_ano_faixa.to_parquet(caminho_faixa, index=False, compression="snappy")
    print(f"  ✓ {caminho_faixa.name}: {len(pop_mun_ano_faixa):,} linhas")

    # ── 6. Relatório final ──────────────────────────────────────
    print("\n" + "=" * 60)
    print("RELATÓRIO FINAL")
    print("=" * 60)
    print(f"Registros totais      : {len(base):,}")
    print(f"Municípios únicos     : {base['cod_mun'].nunique():,}")
    print(f"Anos cobertos         : {sorted(base['ano'].unique())}")
    print(f"Faixas etárias        : {sorted(base['faixa_etaria'].unique())}")
    print(f"\nSoma da população (2024): "
          f"{pop_mun_ano[pop_mun_ano['ano'] == 2024]['populacao_total'].sum():,}")
    print(f"Soma da população (2025): "
          f"{pop_mun_ano[pop_mun_ano['ano'] == 2025]['populacao_total'].sum():,}")
    print(f"\nArquivos gerados em: {DIR_PARQUET.resolve()}")

if __name__ == "__main__":
    main()