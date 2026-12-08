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
verificar_names_e_muns.py
=========================
1) Lista todos os valores DISTINTOS de 'name' por arquivo
2) Identifica municipios na base mas ausentes no BR-DWGD (e vice-versa)
3) Re-compara semana 24/2023 filtrando por name='*_mean'
"""

import duckdb

BRDWGD_DIR = BASE_DIR / "raw" / "climate" / "brdwgd_zenodo"
BASE_PARQUET = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"

ARQUIVOS = {
    "Tmax": BRDWGD_DIR / "Tmax_3.2.3.parquet",
    "Tmin": BRDWGD_DIR / "Tmin_3.2.3.parquet",
    "pr":   BRDWGD_DIR / "pr_3.2.3.parquet",
    "RH":   BRDWGD_DIR / "RH_3.2.3.parquet",
    "Rs":   BRDWGD_DIR / "Rs_3.2.3.parquet",
    "ETo":  BRDWGD_DIR / "ETo_3.2.3.parquet",
}

BASE_COL = {
    "Tmax": "tmax_mean", "Tmin": "tmin_mean", "pr": "pr_sum",
    "RH": "rh_mean", "Rs": "rs_mean", "ETo": "eto_sum",
}
AGG = {"pr": "SUM", "ETo": "SUM"}  # resto = AVG

W_START = "2023-06-11"
W_END = "2023-06-17"
ANO = 2023
SEM = 24
MUNS = [3550308, 1302603, 4314902]

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def main():
    con = duckdb.connect()
    try:
        con.sql("SET threads=4")
    except Exception:
        pass

    # 1. DISTINCT name
    sep("1. VALORES DISTINTOS DE 'name'")
    names_by_file = {}
    for k, p in ARQUIVOS.items():
        print(f"\n  {k}:")
        try:
            rows = con.sql(f"""
                SELECT name, count(*) AS n
                FROM read_parquet('{p.as_posix()}')
                GROUP BY name ORDER BY n DESC
            """).fetchall()
            names_by_file[k] = [r[0] for r in rows]
            for name, n in rows:
                print(f"    {name:<30} {n:>14,}")
        except Exception as e:
            print(f"    [ERRO] {e}")

    # 2. Amostra por name (1 mun, 1 date) para ver o VALOR de cada estatistica
    sep("2. VALORES POR NAME (mun=3550308, date=2023-06-15)")
    for k, p in ARQUIVOS.items():
        print(f"\n  {k}:")
        try:
            rows = con.sql(f"""
                SELECT name, CAST(value AS DOUBLE) AS v
                FROM read_parquet('{p.as_posix()}')
                WHERE code_muni = 3550308 AND date = DATE '2023-06-15'
                ORDER BY name
            """).fetchall()
            for name, v in rows:
                print(f"    {name:<30} {v:>18.4f}")
        except Exception as e:
            print(f"    [ERRO] {e}")

    # 3. Municipios base - BR-DWGD
    sep("3. MUNICIPIOS NA BASE MAS AUSENTES NO BR-DWGD")
    try:
        rows = con.sql(f"""
            WITH b AS (SELECT DISTINCT CAST(cod_mun AS VARCHAR) AS cod
                       FROM read_parquet('{BASE_PARQUET.as_posix()}')),
                 d AS (SELECT DISTINCT CAST(code_muni AS VARCHAR) AS cod
                       FROM read_parquet('{ARQUIVOS["Tmax"].as_posix()}'))
            SELECT b.cod FROM b LEFT JOIN d USING (cod)
            WHERE d.cod IS NULL ORDER BY b.cod
        """).fetchall()
        print(f"  Total: {len(rows)}")
        for r in rows:
            print(f"    {r[0]}")
    except Exception as e:
        print(f"  [ERRO] {e}")

    sep("3b. MUNICIPIOS NO BR-DWGD MAS AUSENTES NA BASE")
    try:
        rows = con.sql(f"""
            WITH b AS (SELECT DISTINCT CAST(cod_mun AS VARCHAR) AS cod
                       FROM read_parquet('{BASE_PARQUET.as_posix()}')),
                 d AS (SELECT DISTINCT CAST(code_muni AS VARCHAR) AS cod
                       FROM read_parquet('{ARQUIVOS["Tmax"].as_posix()}'))
            SELECT d.cod FROM d LEFT JOIN b USING (cod)
            WHERE b.cod IS NULL ORDER BY d.cod
        """).fetchall()
        print(f"  Total: {len(rows)}")
        for r in rows:
            print(f"    {r[0]}")
    except Exception as e:
        print(f"  [ERRO] {e}")

    # 4. Re-comparacao com filtro name='*_mean'
    sep("4. RE-COMPARACAO SEMANA 24/2023 COM FILTRO *_mean")
    for mun in MUNS:
        print(f"\n  === Mun {mun} ===")
        print(f"  {'Var':<6} {'BR-DWGD dia':>12} {'BR-DWGD sem':>12} "
              f"{'Base':>10} {'Match':>8} {'Modo':>6}")
        print(f"  {'-'*6} {'-'*12} {'-'*12} {'-'*10} {'-'*8} {'-'*6}")
        for k, p in ARQUIVOS.items():
            mean_name = next(
                (n for n in names_by_file.get(k, [])
                 if n.lower().endswith("_mean")), None)
            if not mean_name:
                print(f"  {k:<6} [sem *_mean]")
                continue
            try:
                r1 = con.sql(f"""
                    SELECT round(AVG(CAST(value AS DOUBLE)), 3),
                           round(SUM(CAST(value AS DOUBLE)), 3)
                    FROM read_parquet('{p.as_posix()}')
                    WHERE code_muni = {mun}
                      AND date BETWEEN DATE '{W_START}' AND DATE '{W_END}'
                      AND name = '{mean_name}'
                """).fetchone()
                avg_d, sum_w = r1

                r2 = con.sql(f"""
                    SELECT CAST("{BASE_COL[k]}" AS DOUBLE)
                    FROM read_parquet('{BASE_PARQUET.as_posix()}')
                    WHERE CAST(cod_mun AS VARCHAR) = '{mun}'
                      AND ano_epi = {ANO} AND sem_epi = {SEM}
                """).fetchone()
                base_v = r2[0] if r2 else None

                br_v = sum_w if AGG.get(k) == "SUM" else avg_d
                match = "?"
                if (base_v is not None and br_v is not None
                        and base_v != 0):
                    ratio = br_v / base_v
                    match = "~OK" if 0.7 <= ratio <= 1.3 else f"x{ratio:.2f}"

                bv_s = f"{base_v:>10.3f}" if base_v is not None else f"{'None':>10}"
                print(f"  {k:<6} {avg_d:>12.3f} {sum_w:>12.3f} "
                      f"{bv_s} {match:>8} {AGG.get(k,'AVG'):>6}")
            except Exception as e:
                print(f"  {k:<6} [ERRO] {e}")

    sep("FIM")

if __name__ == "__main__":
    main()