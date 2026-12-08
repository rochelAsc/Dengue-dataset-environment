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
investigar_pib_zero.py
"""
import duckdb
V3 = BASE_DIR / "interim" / "base_analitica_dengue_2000_2025_v3.parquet"

con = duckdb.connect()
con.sql("SET threads=4")

print("=" * 80)
print("1. Onde estao as 52 celulas com pib_per_capita <= 0?")
print("=" * 80)
print(con.sql(f"""
    SELECT cod_mun, nome_municipio, uf_sigla, ano_epi,
           count(*) AS n_cells,
           min(pib_mil_reais) AS pib_min,
           max(pib_mil_reais) AS pib_max,
           min(pib_per_capita) AS pc_min
    FROM read_parquet('{V3.as_posix()}')
    WHERE pib_per_capita IS NOT NULL AND pib_per_capita <= 0
    GROUP BY cod_mun, nome_municipio, uf_sigla, ano_epi
    ORDER BY n_cells DESC
""").df().to_string(index=False))

print("\n" + "=" * 80)
print("2. Valores de pib_mil_reais nas celulas afetadas")
print("=" * 80)
print(con.sql(f"""
    SELECT DISTINCT cod_mun, ano_epi, pib_mil_reais, pib_source
    FROM read_parquet('{V3.as_posix()}')
    WHERE pib_per_capita IS NOT NULL AND pib_per_capita <= 0
    ORDER BY cod_mun, ano_epi
""").df().to_string(index=False))

print("\n" + "=" * 80)
print("3. Esses muns tem pib_mil_reais = 0 em outros anos tambem?")
print("=" * 80)
print(con.sql(f"""
    SELECT cod_mun, nome_municipio, ano_epi, pib_mil_reais, pib_source
    FROM read_parquet('{V3.as_posix()}')
    WHERE cod_mun IN (
        SELECT DISTINCT cod_mun FROM read_parquet('{V3.as_posix()}')
        WHERE pib_per_capita IS NOT NULL AND pib_per_capita <= 0
    )
    AND ano_epi BETWEEN 2002 AND 2023
    AND ano_epi IN (SELECT DISTINCT ano_epi
                    FROM read_parquet('{V3.as_posix()}')
                    WHERE pib_per_capita IS NOT NULL AND pib_per_capita <= 0)
    GROUP BY cod_mun, nome_municipio, ano_epi, pib_mil_reais, pib_source
    ORDER BY cod_mun, ano_epi
""").df().to_string(index=False))