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
Leitura robusta dos arquivos .dbc do SINAN Dengue.
Estratégia em camadas:
  1. Tenta pysus.utilities.readdbc.read_dbc (API legada, se existir)
  2. Tenta pyreaddbc.dbc2dbf + dbfread (API atual do pyreaddbc)
  3. Tenta dbc-to-dbf (pure Python) + dbfread (sem DLLs nativas)
"""

import pandas as pd
from dbfread import DBF

# ── Configurações ──────────────────────────────────────────────
DIR_DADOS = RAW_DENGUE / "dados_sinan_dengue_ftp"
DIR_CONVERTIDOS = RAW_DENGUE / "dados_sinan_dbf"
DIR_CONVERTIDOS.mkdir(exist_ok=True)

ARQUIVO_SAIDA = DIR_DADOS / "sinan_dengue_2000_2025.parquet"

# ── Estratégia 1: PySUS legado ────────────────────────────────
def ler_com_pysus(caminho_dbc):
    """Tenta ler via pysus.utilities.readdbc.read_dbc."""
    try:
        from pysus.utilities.readdbc import read_dbc
        df = read_dbc(str(caminho_dbc), encoding="iso-8859-1")
        return df
    except Exception:
        return None

# ── Estratégia 2: pyreaddbc atual + dbfread ───────────────────
def ler_com_pyreaddbc(caminho_dbc):
    """Converte .dbc -> .dbf com pyreaddbc.dbc2dbf e lê com dbfread."""
    try:
        import pyreaddbc
        # A API atual do pyreaddbc expõe dbc2dbf
        if hasattr(pyreaddbc, "dbc2dbf"):
            caminho_dbf = DIR_CONVERTIDOS / caminho_dbc.with_suffix(".dbf").name
            if not caminho_dbf.exists():
                pyreaddbc.dbc2dbf(str(caminho_dbc), str(caminho_dbf))
            return _ler_dbf(caminho_dbf)
    except Exception:
        return None

# ── Estratégia 3: dbc-to-dbf (pure Python) + dbfread ──────────
def ler_com_dbc_to_dbf(caminho_dbc):
    """Converte .dbc -> .dbf com dbc-to-dbf (pure Python) e lê com dbfread."""
    try:
        from dbctodbf import DBCDecompress
        caminho_dbf = DIR_CONVERTIDOS / caminho_dbc.with_suffix(".dbf").name
        if not caminho_dbf.exists():
            dbc = DBCDecompress()
            dbc.decompressFile(str(caminho_dbc), str(caminho_dbf))
        return _ler_dbf(caminho_dbf)
    except Exception:
        return None

# ── Leitor de DBF universal ───────────────────────────────────
def _ler_dbf(caminho_dbf):
    """Lê um arquivo .dbf com dbfread e retorna DataFrame."""
    try:
        tabela = DBF(str(caminho_dbf), encoding="iso-8859-1", raw=True)
        df = pd.DataFrame(iter(tabela))
        return df
    except Exception:
        return None

# ── Pipeline principal ─────────────────────────────────────────
def main():
    arquivos_dbc = sorted(DIR_DADOS.glob("DENGBR*.dbc"))

    if not arquivos_dbc:
        print(f"❌ Nenhum arquivo .dbc encontrado em {DIR_DADOS.resolve()}")
        return

    print(f"Encontrados {len(arquivos_dbc)} arquivos .dbc.\n")

    frames = []
    falhas = []

    for caminho in arquivos_dbc:
        ano = 2000 + int(caminho.stem[-2:])
        print(f"→ Lendo {caminho.name} (ano {ano}) ...")

        # Tenta cada estratégia em ordem
        df = None
        estrategia = None

        for nome, funcao in [
            ("PySUS legado", ler_com_pysus),
            ("pyreaddbc atual", ler_com_pyreaddbc),
            ("dbc-to-dbf", ler_com_dbc_to_dbf),
        ]:
            df = funcao(caminho)
            if df is not None and not df.empty:
                estrategia = nome
                break

        if df is not None and not df.empty:
            df["ano_arquivo"] = ano
            frames.append(df)
            print(f"    ✓ {len(df):,} registros via {estrategia} "
                  f"({df.shape[1]} colunas)")
        else:
            falhas.append(caminho.name)
            print(f"    ✗ Falha em todas as estratégias.")

    if not frames:
        print("\n❌ Nenhum arquivo pôde ser lido.")
        return

    # Consolidação
    print("\nConsolidando...")
    base = pd.concat(frames, ignore_index=True, sort=False)
    print(f"Total: {len(base):,} registros, {base.shape[1]} colunas.")

    base.to_parquet(ARQUIVO_SAIDA, index=False)
    print(f"✓ Salvo em {ARQUIVO_SAIDA.resolve()}")

    # Relatório
    print("\n" + "=" * 60)
    print("RELATÓRIO FINAL")
    print("=" * 60)
    print(f"Arquivos lidos   : {len(frames)}")
    print(f"Arquivos com erro: {len(falhas)}")
    if falhas:
        print(f"  {falhas}")
    print(f"Total de registros: {len(base):,}")
    print(f"Anos presentes    : {sorted(base['ano_arquivo'].unique())}")

if __name__ == "__main__":
    main()