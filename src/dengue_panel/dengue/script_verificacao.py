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
Diagnóstico rápido do PySUS.
"""
import pysus

print(f"Versão do PySUS: {pysus.__version__}")

# Tenta listar os arquivos disponíveis para Dengue em 2024
try:
    bag = pysus.ftp.sinan(disease="deng", year=2024, download=False)
    print(f"Tipo retornado: {type(bag)}")
    print(f"Arquivos encontrados: {len(bag)}")
    for f in bag:
        print(f"  - {f.path}")
except Exception as e:
    print(f"Erro ao listar arquivos: {type(e).__name__} — {e}")

# Tenta listar datasets disponíveis
try:
    datasets = pysus.list_files("SINAN")
    print(f"\nDatasets SINAN disponíveis: {datasets}")
except Exception as e:
    print(f"Erro ao listar datasets: {type(e).__name__} — {e}")