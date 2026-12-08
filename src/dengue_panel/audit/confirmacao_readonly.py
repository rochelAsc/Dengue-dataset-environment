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

import duckdb
con = duckdb.connect()
con.sql("SET threads=4")

principal = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"
cols = [r[0] for r in con.sql(
    f"DESCRIBE SELECT * FROM read_parquet('{principal.as_posix()}')"
).fetchall()]
nrows = con.sql(
    f"SELECT count(*) FROM read_parquet('{principal.as_posix()}')"
).fetchone()[0]
casos = con.sql(
    f"SELECT SUM(casos_confirmados) FROM read_parquet('{principal.as_posix()}')"
).fetchone()[0]

print(f"Principal: {len(cols)} cols, {nrows:,} linhas, {casos:,} casos")
print(f"Esperado:  80 cols, 7,604,415 linhas, 21,587,091 casos")

# Distribuicao eto_source (deve bater com o fase2b)
print("\nDistribuicao eto_source:")
for src, n in con.sql(f"""
    SELECT eto_source, count(*) AS n
    FROM read_parquet('{principal.as_posix()}')
    GROUP BY eto_source ORDER BY n DESC
""").fetchall():
    print(f"  {src:<25} {n:>12,}")