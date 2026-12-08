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
Inspeciona os schemas dos Parquets anuais e agrupa por similaridade.
"""
import pyarrow.parquet as pq

DIR_PARQUET = RAW_DENGUE / "dados_sinan_parquet"
arquivos = sorted(DIR_PARQUET.glob("sinan_dengue_*.parquet"))

# Coleta colunas por ano
colunas_por_ano = {}
for f in arquivos:
    ano = int(f.stem.split("_")[-1])
    schema = pq.read_schema(f)
    colunas_por_ano[ano] = set(schema.names)

# Agrupa anos com o mesmo conjunto de colunas
grupos = {}
for ano, cols in colunas_por_ano.items():
    chave = frozenset(cols)
    grupos.setdefault(chave, []).append(ano)

print(f"Total de anos: {len(colunas_por_ano)}")
print(f"Grupos de schema distintos: {len(grupos)}\n")

for i, (cols, anos) in enumerate(sorted(grupos.items(), key=lambda x: min(x[1])), 1):
    anos_ord = sorted(anos)
    print("=" * 70)
    print(f"GRUPO {i}: {len(cols)} colunas | anos {anos_ord[0]}–{anos_ord[-1]}")
    print(f"Anos: {anos_ord}")
    print("=" * 70)
    for c in sorted(cols):
        print(f"  {c}")
    print()

# Colunas comuns a TODOS os grupos
comuns = set.intersection(*[set(cols) for cols in grupos.keys()])
print("=" * 70)
print(f"COLUNAS COMUNS A TODOS OS GRUPOS: {len(comuns)}")
print("=" * 70)
for c in sorted(comuns):
    print(f"  {c}")

# Colunas exclusivas por grupo
print("\n" + "=" * 70)
print("COLUNAS EXCLUSIVAS DE CADA GRUPO")
print("=" * 70)
for i, (cols, anos) in enumerate(sorted(grupos.items(), key=lambda x: min(x[1])), 1):
    exclusivas = set(cols) - comuns
    anos_ord = sorted(anos)
    print(f"\nGRUPO {i} ({anos_ord[0]}–{anos_ord[-1]}): {len(exclusivas)} exclusivas")
    for c in sorted(exclusivas):
        print(f"  {c}")