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

import pandas as pd

pop = pd.read_parquet("dados_populacao_parquet/pop_mun_ano.parquet")
totais = pop.groupby("ano")["populacao_total"].sum().astype("int64")
print("População total Brasil por ano:")
for ano, t in totais.items():
    print(f"  {ano}: {t:>13,}")