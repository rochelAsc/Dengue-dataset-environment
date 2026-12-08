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
inspecionar_brdwgd_zenodo.py (v2)
=================================
Diagnostico read-only dos Parquets do BR-DWGD baixados do Zenodo.
Auto-detecta nomes de colunas; nao assume schema.

Uso:
    python inspecionar_brdwgd_zenodo.py
"""

import sys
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

GAP_START = "2020-08-01"
GAP_END = "2024-03-20"

# CDC week 24 de 2023 = 2023-06-11 a 2023-06-17
COMPARE_WEEK_START = "2023-06-11"
COMPARE_WEEK_END = "2023-06-17"
COMPARE_ANO = 2023
COMPARE_SEM = 24
COMPARE_MUNS = [3550308, 1302603, 4314902]  # SP, Manaus, POA

# Mapeamento base: nome do BR-DWGD -> coluna na base
VAR_TO_BASE = {
    "Tmax": "tmax_mean",
    "Tmin": "tmin_mean",
    "pr": "pr_sum",
    "RH": "rh_mean",
    "Rs": "rs_mean",
    "ETo": "eto_sum",
}

# Agregacao semanal esperada na base (para comparacao)
VAR_AGG_BASE = {
    "Tmax": "AVG",  # base tem tmax_mean = media semanal de tmax diarios
    "Tmin": "AVG",
    "pr": "SUM",    # base tem pr_sum = soma semanal
    "RH": "AVG",
    "Rs": "AVG",
    "ETo": "SUM",   # base tem eto_sum = soma semanal
}

NUMERIC_TYPES = {
    "DOUBLE", "FLOAT", "INTEGER", "BIGINT", "INT32", "INT64",
    "DECIMAL", "REAL", "SMALLINT", "TINYINT", "INT16", "UINT8",
    "UINT16", "UINT32", "UINT64", "HUGEINT",
}

MUNI_CANDIDATES = ["code_muni", "cod_mun", "codmun", "code_mun",
                   "municipio", "id_municipio", "geocodigo"]
DATE_CANDIDATES = ["date", "data", "dt", "dia", "datahora", "timestamp"]

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def show(con, sql, title=None, max_rows=50):
    if title:
        print(f"\n--- {title} ---")
    try:
        con.sql(sql).show(max_rows=max_rows)
    except Exception as e:
        print(f"  [ERRO] {e}")

def detect_columns(con, path):
    """Detecta nomes de colunas muni, date, e values."""
    try:
        rows = con.sql(
            f"DESCRIBE SELECT * FROM read_parquet('{path.as_posix()}')"
        ).fetchall()
    except Exception as e:
        return {"erro": str(e), "muni": None, "date": None,
                "values": [], "all": [], "types": {}}

    names = [r[0] for r in rows]
    types = {r[0]: r[1].upper() for r in rows}

    muni_col = None
    for cand in MUNI_CANDIDATES:
        for c in names:
            if c.lower() == cand:
                muni_col = c
                break
        if muni_col:
            break

    date_col = None
    for cand in DATE_CANDIDATES:
        for c in names:
            if c.lower() == cand:
                date_col = c
                break
        if date_col:
            break

    # Considera apenas colunas numericas que nao sao muni/date
    # (inclui colunas com tipos que contem "INT" ou "DOUBLE" etc)
    def is_numeric(t):
        tu = t.upper()
        return (tu in NUMERIC_TYPES
                or tu.startswith("DECIMAL")
                or tu.startswith("INT")
                or tu.startswith("UINT")
                or tu.startswith("FLOAT")
                or tu.startswith("DOUBLE"))

    value_cols = [
        c for c in names
        if c not in (muni_col, date_col) and is_numeric(types[c])
    ]

    return {
        "muni": muni_col,
        "date": date_col,
        "values": value_cols,
        "all": names,
        "types": types,
        "erro": None,
    }

def main():
    sep("0. ARQUIVOS")
    for k, p in ARQUIVOS.items():
        if not p.exists():
            print(f"  [MISS] {k}: {p}")
            sys.exit(1)
        print(f"  [OK] {k}: {p.name} ({p.stat().st_size/1024**3:.2f} GB)")

    con = duckdb.connect()
    try:
        con.sql("SET threads=4")
    except Exception:
        pass

    # ------------------------------------------------------------
    # 1. Schema
    # ------------------------------------------------------------
    sep("1. SCHEMA (todas as colunas e tipos)")
    schemas = {}
    for k, p in ARQUIVOS.items():
        print(f"\n  {k}:")
        try:
            rows = con.sql(
                f"DESCRIBE SELECT * FROM read_parquet('{p.as_posix()}')"
            ).fetchall()
            schemas[k] = rows
            for col_name, col_type, *_ in rows:
                print(f"    {col_name:<30} {col_type}")
        except Exception as e:
            print(f"    [ERRO] {e}")

    # ------------------------------------------------------------
    # 2. Auto-deteccao de colunas
    # ------------------------------------------------------------
    sep("2. AUTO-DETECCAO DE COLUNAS")
    detections = {}
    for k, p in ARQUIVOS.items():
        d = detect_columns(con, p)
        detections[k] = d
        print(f"\n  {k}:")
        if d["erro"]:
            print(f"    [ERRO] {d['erro']}")
            continue
        print(f"    muni    -> {d['muni']}")
        print(f"    date    -> {d['date']}")
        print(f"    values  -> {d['values']}")
        if d["muni"] is None or d["date"] is None:
            print(f"    [AVISO] Nao foi possivel detectar muni/date; "
                  f"algumas secoes serao puladas")

    # ------------------------------------------------------------
    # 3. Amostra (5 linhas)
    # ------------------------------------------------------------
    sep("3. AMOSTRA (5 linhas por arquivo)")
    for k, p in ARQUIVOS.items():
        print(f"\n  {k}:")
        show(con, f"SELECT * FROM read_parquet('{p.as_posix()}') LIMIT 5",
             max_rows=10)

    # ------------------------------------------------------------
    # 4. Range de datas
    # ------------------------------------------------------------
    sep("4. RANGE DE DATAS")
    for k, p in ARQUIVOS.items():
        d = detections[k]
        if not d["date"]:
            print(f"\n  {k}: [SKIP] sem coluna de data detectada")
            continue
        print(f"\n  {k} (coluna '{d['date']}'):")
        show(
            con,
            f"""SELECT min("{d['date']}") AS data_min,
                       max("{d['date']}") AS data_max,
                       count(*) AS n_linhas,
                       count(DISTINCT "{d['date']}") AS n_dias
                FROM read_parquet('{p.as_posix()}')""",
        )

    # ------------------------------------------------------------
    # 5. Municipios
    # ------------------------------------------------------------
    sep("5. MUNICIPIOS")
    for k, p in ARQUIVOS.items():
        d = detections[k]
        if not d["muni"]:
            print(f"\n  {k}: [SKIP] sem coluna de municipio detectada")
            continue
        print(f"\n  {k} (coluna '{d['muni']}'):")
        show(
            con,
            f"""SELECT count(DISTINCT "{d['muni']}") AS n_muns,
                       min(LENGTH(CAST("{d['muni']}" AS VARCHAR))) AS min_dig,
                       max(LENGTH(CAST("{d['muni']}" AS VARCHAR))) AS max_dig
                FROM read_parquet('{p.as_posix()}')""",
        )

    # ------------------------------------------------------------
    # 6. Estatisticas por coluna de valor (todas)
    # ------------------------------------------------------------
    sep("6. ESTATISTICAS POR COLUNA DE VALOR (gap 2020-08 a 2024-03-20)")
    for k, p in ARQUIVOS.items():
        d = detections[k]
        if not d["values"] or not d["date"]:
            print(f"\n  {k}: [SKIP] colunas insuficientes")
            continue
        print(f"\n  {k} (colunas: {d['values']}):")
        for vc in d["values"]:
            try:
                con.sql(f"""
                SELECT '{k}' AS var, '{vc}' AS col,
                       count(*) AS n,
                       round(min(CAST("{vc}" AS DOUBLE)), 3) AS vmin,
                       round(max(CAST("{vc}" AS DOUBLE)), 3) AS vmax,
                       round(avg(CAST("{vc}" AS DOUBLE)), 3) AS vavg,
                       sum(CASE WHEN "{vc}" IS NULL THEN 1 ELSE 0 END) AS nulos
                FROM read_parquet('{p.as_posix()}')
                WHERE "{d['date']}" BETWEEN DATE '{GAP_START}'
                                        AND DATE '{GAP_END}'
                """).show(max_rows=10)
            except Exception as e:
                print(f"    {vc}: [ERRO] {e}")

    # ------------------------------------------------------------
    # 7. Cobertura do gap
    # ------------------------------------------------------------
    sep("7. COBERTURA DO GAP (2020-08-01 a 2024-03-20)")
    print("  Esperado: ~5.570 muns x ~1327 dias = ~7,4M linhas por arquivo")
    for k, p in ARQUIVOS.items():
        d = detections[k]
        if not d["muni"] or not d["date"]:
            print(f"\n  {k}: [SKIP]")
            continue
        print(f"\n  {k}:")
        show(
            con,
            f"""SELECT count(*) AS n_linhas,
                       count(DISTINCT "{d['muni']}") AS n_muns,
                       count(DISTINCT "{d['date']}") AS n_dias,
                       min("{d['date']}") AS d_min,
                       max("{d['date']}") AS d_max
                FROM read_parquet('{p.as_posix()}')
                WHERE "{d['date']}" BETWEEN DATE '{GAP_START}'
                                        AND DATE '{GAP_END}'""",
        )

    # ------------------------------------------------------------
    # 8. Fernando de Noronha
    # ------------------------------------------------------------
    sep("8. FERNANDO DE NORONHA (2605459) NO BR-DWGD")
    for k, p in ARQUIVOS.items():
        d = detections[k]
        if not d["muni"] or not d["date"]:
            print(f"  {k}: [SKIP]")
            continue
        try:
            r = con.sql(f"""
            SELECT count(*) FROM read_parquet('{p.as_posix()}')
            WHERE CAST("{d['muni']}" AS VARCHAR) = '2605459'
              AND "{d['date']}" BETWEEN DATE '{GAP_START}'
                                    AND DATE '{GAP_END}'
            """).fetchone()
            print(f"  {k}: {r[0]} linhas")
        except Exception as e:
            print(f"  {k}: [ERRO] {e}")

    # ------------------------------------------------------------
    # 9. Comparacao semanal com NASA POWER (na base)
    # ------------------------------------------------------------
    if BASE_PARQUET.exists():
        sep(f"9. COMPARACAO SEMANAL (CDC semana {COMPARE_SEM}/{COMPARE_ANO})")
        print(f"  Semana: {COMPARE_WEEK_START} a {COMPARE_WEEK_END}")
        print(f"  BR-DWGD: agregado na semana; Base: valor semanal direto")
        print(f"  Municipios: {COMPARE_MUNS}")

        for mun in COMPARE_MUNS:
            print(f"\n  === Municipio {mun} ===")
            print(f"  {'Var':<6} {'BR-DWGD (dia)':>15} {'BR-DWGD (sem)':>15} "
                  f"{'Base (sem)':>12} {'Match':>8}")
            print(f"  {'-'*6} {'-'*15} {'-'*15} {'-'*12} {'-'*8}")

            for var in ARQUIVOS:
                d = detections.get(var, {})
                if (not d or not d["muni"] or not d["date"]
                        or not d["values"]):
                    print(f"  {var:<6} [SKIP: colunas nao detectadas]")
                    continue

                vc = d["values"][0]
                agg = VAR_AGG_BASE[var]
                base_col = VAR_TO_BASE[var]

                # BR-DWGD: agregado da semana (mean ou sum)
                try:
                    if agg == "SUM":
                        sql_br = f"""
                        SELECT round(sum(CAST("{vc}" AS DOUBLE)), 3),
                               round(avg(CAST("{vc}" AS DOUBLE)), 3)
                        FROM read_parquet('{ARQUIVOS[var].as_posix()}')
                        WHERE CAST("{d['muni']}" AS VARCHAR) = '{mun}'
                          AND "{d['date']}" BETWEEN DATE '{COMPARE_WEEK_START}'
                                                AND DATE '{COMPARE_WEEK_END}'
                        """
                    else:
                        sql_br = f"""
                        SELECT round(avg(CAST("{vc}" AS DOUBLE)), 3),
                               round(avg(CAST("{vc}" AS DOUBLE)), 3)
                        FROM read_parquet('{ARQUIVOS[var].as_posix()}')
                        WHERE CAST("{d['muni']}" AS VARCHAR) = '{mun}'
                          AND "{d['date']}" BETWEEN DATE '{COMPARE_WEEK_START}'
                                                AND DATE '{COMPARE_WEEK_END}'
                        """
                    br_week, br_mean = con.sql(sql_br).fetchone()
                except Exception as e:
                    print(f"  {var:<6} [ERRO BR] {e}")
                    continue

                # Base: valor da semana 24/2023
                try:
                    sql_base = f"""
                    SELECT round(CAST("{base_col}" AS DOUBLE), 3)
                    FROM read_parquet('{BASE_PARQUET.as_posix()}')
                    WHERE CAST(cod_mun AS VARCHAR) = '{mun}'
                      AND ano_epi = {COMPARE_ANO}
                      AND sem_epi = {COMPARE_SEM}
                    """
                    base_val = con.sql(sql_base).fetchone()
                    base_val = base_val[0] if base_val else None
                except Exception as e:
                    print(f"  {var:<6} [ERRO base] {e}")
                    continue

                match = "?"
                if base_val and br_week and base_val != 0:
                    ratio = br_week / base_val if agg == "SUM" else \
                            (br_mean / base_val if base_val != 0 else 0)
                    if 0.7 <= ratio <= 1.3:
                        match = "~OK"
                    else:
                        match = f"x{ratio:.2f}"

                print(f"  {var:<6} {br_mean:>15} {br_week:>15} "
                      f"{base_val:>12} {match:>8}")

        # Tambem compara cod_mun entre base e BR-DWGD
        sep("9b. MUNICIPIOS: base vs BR-DWGD")
        show(
            con,
            f"""SELECT count(DISTINCT cod_mun) AS muns_base
                FROM read_parquet('{BASE_PARQUET.as_posix()}')""",
        )
        for k in ["Tmax"]:
            d = detections[k]
            show(
                con,
                f"""SELECT count(DISTINCT "{d['muni']}") AS muns_brdwgd
                    FROM read_parquet('{ARQUIVOS[k].as_posix()}')""",
            )

    # ------------------------------------------------------------
    # 10. Resumo / decisoes
    # ------------------------------------------------------------
    sep("10. RESUMO / DECISOES")
    print("""
  Anote os seguintes pontos:

  1) SCHEMA EXATO de cada arquivo (secao 1)
     - Nome da coluna de municipio (ex: 'code_muni')
     - Nome da coluna de data (ex: 'date')
     - Nomes das colunas de valor (ex: 'mean', 'max', 'min', 'sum')

  2) Se cada arquivo tem UMA ou VARIAS colunas de valor
     (alguns podem ter mean/max/min para o mesmo indicador;
      precisamos escolher qual usar no merge)

  3) Range de datas real (secao 4)
     - Confirma 1961-01-01 a 2024-03-20?
     - Se max < 2024-03-20, o gap e maior que esperado

  4) Se Fernando de Noronha (2605459) tem dados (secao 8)
     - Se sim: podemos usar BR-DWGD para Noronha a partir de 2024-03
     - Se nao: manter NaN e documentar

  5) Se a comparacao semanal (secao 9) mostra valores proximos
     - pr: soma BR-DWGD ~ soma NASA (mesma ordem de grandeza)
     - Tmax: media BR-DWGD ~ media NASA (~1-3 graus de diferenca)
     - Se muito diferentes: verificar unidades ou timezone

  6) Se cod_mun na base e code_muni no BR-DWGD tem o mesmo formato
     (ambos 7 digitos; se BR-DWGD for int, a comparacao via CAST funciona)
""")

if __name__ == "__main__":
    main()