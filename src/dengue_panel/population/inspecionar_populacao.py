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
Inspeciona a estrutura dos DBFs populacionais do DATASUS.
Mostra colunas, tipos e primeiras linhas de alguns anos-chave.
"""

from dbfread import DBF
import pandas as pd

DIR_EXTRAIDOS = RAW_POPULATION / "dados_populacao_extraidos"

# Anos-chave para verificar possíveis mudanças de schema
ANOS_VERIFICAR = [2000, 2007, 2010, 2015, 2020, 2022, 2025]

def encontrar_dbf(ano):
    """Localiza o arquivo .dbf dentro da pasta do ano."""
    pasta = DIR_EXTRAIDOS / str(ano)
    if not pasta.exists():
        return None
    dbfs = list(pasta.glob("*.dbf")) + list(pasta.glob("*.DBF"))
    return dbfs[0] if dbfs else None

def inspecionar(caminho):
    print("=" * 70)
    print(f"ARQUIVO: {caminho}")
    print("=" * 70)

    # Lê apenas o header e as primeiras 5 linhas
    tabela = DBF(str(caminho), encoding="iso-8859-1", load=False,
                 ignore_missing_memofile=True)
    campos = tabela.field_names
    print(f"\nColunas ({len(campos)}):")
    for c in campos:
        print(f"  {c}")

    # Amostra
    print("\nPrimeiros 5 registros:")
    amostra = []
    for i, rec in enumerate(tabela):
        amostra.append(rec)
        if i >= 4:
            break
    df = pd.DataFrame(amostra)
    print(df.to_string())

    # Contagem total
    tabela2 = DBF(str(caminho), encoding="iso-8859-1", load=False,
                  ignore_missing_memofile=True)
    n = sum(1 for _ in tabela2)
    print(f"\nTotal de registros: {n:,}")
    print()

def main():
    for ano in ANOS_VERIFICAR:
        caminho = encontrar_dbf(ano)
        if caminho:
            inspecionar(caminho)
        else:
            print(f"⚠ Ano {ano}: arquivo não encontrado\n")

if __name__ == "__main__":
    main()