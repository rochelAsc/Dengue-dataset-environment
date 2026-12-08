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
investigar_unknown.py
=====================
Le base_v2, identifica onde estao as 7.083 celulas unknown e
as 378 celulas com clima_source=nasa_power dentro do gap BR-DWGD.
"""

import duckdb
V2 = BASE_DIR / "interim" / "base_analitica_dengue_2000_2025_v2.parquet"

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

con = duckdb.connect()
con.sql("SET threads=4")

# 1. Onde estao as 7.083 unknown?
sep("1. UNKNOWN por (ano_epi, sem_epi) — top 20")
print(con.sql(f"""
    SELECT ano_epi, sem_epi, count(*) AS n
    FROM read_parquet('{V2.as_posix()}')
    WHERE eto_source = 'unknown'
    GROUP BY ano_epi, sem_epi
    ORDER BY n DESC LIMIT 20
""").df().to_string(index=False))

sep("2. UNKNOWN por UF")
print(con.sql(f"""
    SELECT uf_sigla, count(*) AS n, count(DISTINCT cod_mun) AS muns
    FROM read_parquet('{V2.as_posix()}')
    WHERE eto_source = 'unknown'
    GROUP BY uf_sigla ORDER BY n DESC
""").df().to_string(index=False))

sep("3. UNKNOWN por cod_mun (top 20)")
print(con.sql(f"""
    SELECT cod_mun, nome_municipio, count(*) AS n
    FROM read_parquet('{V2.as_posix()}')
    WHERE eto_source = 'unknown'
    GROUP BY cod_mun, nome_municipio
    ORDER BY n DESC LIMIT 20
""").df().to_string(index=False))

sep("4. Os 6 muns sem BR-DWGD: quantas unknown cada um?")
print(con.sql(f"""
    SELECT cod_mun, count(*) AS n_unknown
    FROM read_parquet('{V2.as_posix()}')
    WHERE cod_mun IN ('1504752','4212650','4220000',
                      '4314548','5006275','5101837')
      AND eto_source = 'unknown'
    GROUP BY cod_mun ORDER BY cod_mun
""").df().to_string(index=False))

# 5. Células no gap (2020-W32 a 2024-W11) com clima_source != brdwgd_zenodo
#    (exceto os 6 muns sem BR-DWGD, que DEVEM ser nasa_power)
sep("5. No gap com clima_source='nasa_power' — top 30")
print(con.sql(f"""
    SELECT ano_epi, sem_epi, count(*) AS n
    FROM read_parquet('{V2.as_posix()}')
    WHERE clima_source = 'nasa_power'
      AND (ano_epi > 2020 OR sem_epi >= 32)
      AND (ano_epi < 2024 OR sem_epi <= 11)
      AND cod_mun NOT IN ('1504752','4212650','4220000',
                          '4314548','5006275','5101837')
    GROUP BY ano_epi, sem_epi
    ORDER BY n DESC LIMIT 30
""").df().to_string(index=False))

# 6. Semanas com n_dias < 7 no gap (sinal de dado faltante no BR-DWGD Zenodo)
sep("6. Semanas do gap com n_dias_pr < 7 (dado parcial)")
print(con.sql(f"""
    SELECT ano_epi, sem_epi, count(*) AS n_cells,
           round(avg(n_dias_pr), 2) AS avg_n_dias_pr
    FROM read_parquet('{V2.as_posix()}')
    WHERE clima_source = 'brdwgd_zenodo'
      AND n_dias_pr < 7
    GROUP BY ano_epi, sem_epi
    ORDER BY ano_epi, sem_epi LIMIT 30
""").df().to_string(index=False))

sep("7. Verificar BR-DWGD Zenodo: quais semanas tem pr_sum NULL?")
BRDWGD = BASE_DIR / "interim" / "brdwgd_semanal_2020_2024.parquet"
print(con.sql(f"""
    SELECT ano_epi, sem_epi,
           sum(CASE WHEN pr_sum IS NULL THEN 1 ELSE 0 END) AS n_pr_null,
           sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END) AS n_eto_null
    FROM read_parquet('{BRDWGD.as_posix()}')
    WHERE pr_sum IS NULL OR eto_sum IS NULL
    GROUP BY ano_epi, sem_epi
    ORDER BY ano_epi, sem_epi LIMIT 30
""").df().to_string(index=False))

sep("8. Quantas celulas no BR-DWGD semanal tem pr_sum NULL no total")
print(con.sql(f"""
    SELECT
        count(*) AS total,
        sum(CASE WHEN pr_sum IS NULL THEN 1 ELSE 0 END) AS n_pr_null,
        sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END) AS n_eto_null,
        sum(CASE WHEN tmax_mean IS NULL THEN 1 ELSE 0 END) AS n_tmax_null
    FROM read_parquet('{BRDWGD.as_posix()}')
""").df().to_string(index=False))

sep("FIM")