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
Verificação de integridade dos arquivos .dbf gerados.
Não carrega os dados em memória — usa streaming do dbfread.
"""

from dbfread import DBF

DIR_DBF = RAW_DENGUE / "dados_sinan_dbf"

for caminho in sorted(DIR_DBF.glob("DENGBR*.dbf")):
    try:
        tabela = DBF(str(caminho), encoding="iso-8859-1", raw=True, ignore_missing_memofile=True)
        # Conta registros sem materializar
        n_registros = sum(1 for _ in tabela)
        n_colunas = len(tabela.field_names)
        # Pega o primeiro registro como amostra
        amostra = next(iter(DBF(str(caminho), encoding="iso-8859-1", raw=True, ignore_missing_memofile=True)))
        primeiras_cols = list(amostra.keys())[:5]
        print(f"✓ {caminho.name}: {n_registros:,} registros, {n_colunas} colunas")
        print(f"    Exemplo: {[(c, amostra[c]) for c in primeiras_cols]}")
    except Exception as e:
        print(f"✗ {caminho.name}: {type(e).__name__} — {e}")