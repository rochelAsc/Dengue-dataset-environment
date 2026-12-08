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
fase3_merge_pib.py (v2)
=======================
Fase 3: Merge do PIB 2022-2023 na base analitica.

Correcoes v2:
- Fix 1 (CRITICO): JOIN usa d.ano (nao d.ano_epi). pib_2022_2023.parquet
  tem colunas [cod_mun, ano, pib_mil_reais], nao [..., ano_epi, ...].
- Fix 2 (CRITICO): sanity_* usam FROM {table} (nao read_parquet('{table}')).
- Fix 3 (IMPORTANTE): b.* EXCLUDE (...) em vez de * EXCLUDE (...).
- Fix 4 (MENOR): casos_ano filtra populacao_total > 0.

Uso:
    python fase3_merge_pib.py --dry-run
    python fase3_merge_pib.py
"""

import argparse
import sys
import time
import duckdb

PIB_2223 = BASE_DIR / "raw" / "socio" / "pib_2022_2023.parquet"
BASE_PARQUET = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"
OUT_PARQUET = BASE_DIR / "interim" / "base_analitica_dengue_2000_2025_v3.parquet"

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def sanity_incidencia(con, table_name):
    """Incidencia nacional por ano (populacao com DISTINCT mun-ano)."""
    print(f"\n--- Incidencia nacional por ano ({table_name}) ---")
    print(con.sql(f"""
        WITH pop_ano AS (
            SELECT ano_epi, SUM(pop_total) AS pop_total
            FROM (
                SELECT DISTINCT cod_mun, ano_epi,
                       populacao_total AS pop_total
                FROM {table_name}
                WHERE populacao_total IS NOT NULL
                  AND populacao_total > 0
            )
            GROUP BY ano_epi
        ),
        casos_ano AS (
            SELECT ano_epi, SUM(casos_confirmados) AS casos
            FROM {table_name}
            WHERE populacao_total IS NOT NULL
              AND populacao_total > 0
            GROUP BY ano_epi
        )
        SELECT c.ano_epi,
               c.casos,
               round(p.pop_total, 0) AS pop,
               round(c.casos * 100000.0 / p.pop_total, 1) AS incid_100k
        FROM casos_ano c
        JOIN pop_ano p USING (ano_epi)
        WHERE c.ano_epi BETWEEN 2013 AND 2025
        ORDER BY c.ano_epi
    """).df().to_string(index=False))

    print("\n  Esperado:")
    print("    2013: ~590   2015: ~650   2019: ~628")
    print("    2024: ~2.829 (recorde historico)")

def sanity_regional(con, table_name):
    """Incidencia acumulada regional 2000-2025 (populacao com DISTINCT)."""
    print(f"\n--- Gradiente regional (casos/pop acumulados 2000-2025) ---")
    print(con.sql(f"""
        WITH pop_reg AS (
            SELECT regiao_sigla, SUM(pop_total) AS pop_total
            FROM (
                SELECT DISTINCT cod_mun, ano_epi, regiao_sigla,
                       populacao_total AS pop_total
                FROM {table_name}
                WHERE populacao_total IS NOT NULL
                  AND populacao_total > 0
                  AND regiao_sigla IS NOT NULL
                  AND ano_epi BETWEEN 2000 AND 2025
            )
            GROUP BY regiao_sigla
        ),
        casos_reg AS (
            SELECT regiao_sigla, SUM(casos_confirmados) AS casos
            FROM {table_name}
            WHERE populacao_total IS NOT NULL
              AND populacao_total > 0
              AND regiao_sigla IS NOT NULL
              AND ano_epi BETWEEN 2000 AND 2025
            GROUP BY regiao_sigla
        )
        SELECT c.regiao_sigla,
               c.casos,
               round(p.pop_total, 0) AS pop_acum,
               round(c.casos * 100000.0 / p.pop_total, 1) AS incid_100k
        FROM casos_reg c
        JOIN pop_reg p USING (regiao_sigla)
        ORDER BY incid_100k DESC
    """).df().to_string(index=False))

    print("\n  Esperado (dos handoffs): CO > SE > S > N > NE")
    print("  (CO ~726, SE ~543, S ~328, N ~216, NE ~203)")

def merge_pib(con):
    # Carrega pib_2022_2023 como view (leve, 11K linhas)
    con.sql(f"""
        CREATE OR REPLACE TEMP VIEW pib_2223 AS
        SELECT * FROM read_parquet('{PIB_2223.as_posix()}')
    """)
    n_pib = con.sql("SELECT count(*) FROM pib_2223").fetchone()[0]
    n_muns = con.sql(
        "SELECT count(DISTINCT cod_mun) FROM pib_2223"
    ).fetchone()[0]
    anos_pib = con.sql(
        "SELECT DISTINCT ano FROM pib_2223 ORDER BY ano"
    ).fetchall()
    print(f"  pib_2223: {n_pib:,} linhas, {n_muns} muns, "
          f"anos={[a[0] for a in anos_pib]}")

    # Fix 1: d.ano (nao d.ano_epi)
    # Fix 3: b.* EXCLUDE (nao * EXCLUDE)
    sql = f"""
    CREATE OR REPLACE TABLE base_v3 AS
    SELECT
        b.* EXCLUDE (pib_mil_reais, pib_per_capita),
        COALESCE(d.pib_mil_reais, b.pib_mil_reais) AS pib_mil_reais,
        CASE
            WHEN b.populacao_total > 0
                 AND COALESCE(d.pib_mil_reais, b.pib_mil_reais) IS NOT NULL
                THEN (COALESCE(d.pib_mil_reais, b.pib_mil_reais) * 1000.0)
                     / b.populacao_total
            ELSE NULL
        END AS pib_per_capita,
        CASE
            WHEN b.pib_mil_reais IS NOT NULL
                 AND b.ano_epi BETWEEN 2002 AND 2021
                THEN 'sidra_5938'
            WHEN d.pib_mil_reais IS NOT NULL
                THEN 'ibge_2022_2023'
            ELSE NULL
        END AS pib_source
    FROM read_parquet('{BASE_PARQUET.as_posix()}') b
    LEFT JOIN pib_2223 d
      ON b.cod_mun = d.cod_mun
      AND b.ano_epi = d.ano
    """
    t0 = time.time()
    con.sql(sql)
    dur = time.time() - t0
    n = con.sql("SELECT count(*) FROM base_v3").fetchone()[0]
    print(f"  base_v3 criada: {n:,} linhas ({dur:.1f}s)")

def validate(con):
    sep("VALIDACAO")

    r = con.sql(f"""
        SELECT
            (SELECT count(*) FROM base_v3) AS v3,
            (SELECT count(*) FROM read_parquet('{BASE_PARQUET.as_posix()}'))
                AS v2
    """).fetchone()
    print(f"  Row count: v3={r[0]:,} v2={r[1]:,} -> "
          f"{'OK' if r[0] == r[1] == 7_604_415 else 'FALHOU'}")

    r = con.sql(f"""
        SELECT
            (SELECT SUM(casos_confirmados) FROM base_v3) AS v3,
            (SELECT SUM(casos_confirmados)
             FROM read_parquet('{BASE_PARQUET.as_posix()}')) AS v2
    """).fetchone()
    print(f"  Casos confirmados: v3={r[0]:,} v2={r[1]:,} -> "
          f"{'OK' if r[0] == r[1] == 21_587_091 else 'FALHOU'}")

    n_cols = len(con.sql("DESCRIBE SELECT * FROM base_v3").fetchall())
    print(f"  Schema: {n_cols} colunas -> "
          f"{'OK (80 = 79 + pib_source)' if n_cols == 80 else 'ATENCAO'}")

    print("\n  Distribuicao pib_source:")
    for src, n in con.sql("""
        SELECT COALESCE(pib_source, '(NULL)') AS src, count(*) AS n
        FROM base_v3
        GROUP BY pib_source ORDER BY n DESC
    """).fetchall():
        print(f"    {src:<20} {n:>12,}")

    print("\n  null_pib por ano:")
    print(con.sql("""
        SELECT ano_epi,
               count(*) AS total,
               sum(CASE WHEN pib_mil_reais IS NULL THEN 1 ELSE 0 END)
                   AS null_pib,
               round(100.0 * sum(CASE WHEN pib_mil_reais IS NULL
                                       THEN 1 ELSE 0 END) / count(*), 1)
                   AS pct_null
        FROM base_v3
        GROUP BY ano_epi ORDER BY ano_epi
    """).df().to_string(index=False))

    print("\n  Spot check pib_per_capita 2022-2023 (SP, Manaus, POA):")
    print(f"  {'Mun':<10} {'Ano':<6} {'PIB (mil R$)':>15} "
          f"{'Pop':>12} {'Per capita (R$)':>18}")
    for mun in ["3550308", "1302603", "4314902"]:
        for ano in [2022, 2023]:
            r = con.sql(f"""
                SELECT pib_mil_reais, populacao_total, pib_per_capita
                FROM base_v3
                WHERE cod_mun = '{mun}' AND ano_epi = {ano}
                LIMIT 1
            """).fetchone()
            if r and r[0] is not None:
                print(f"  {mun:<10} {ano:<6} {r[0]:>15,.0f} "
                      f"{r[1]:>12,.0f} {r[2]:>18,.0f}")
            else:
                print(f"  {mun:<10} {ano:<6} {'(sem PIB)':>15}")

    # Fix 2: usa "base_v3" (tabela) em vez de read_parquet
    sep("SANITY EPIDEMIOLOGICO (query corrigida)")
    sanity_incidencia(con, "base_v3")

    sep("SANITY REGIONAL (query corrigida)")
    sanity_regional(con, "base_v3")

    print("\n  Muns SEM PIB 2022-2023 (esperado: 1-2, ex: Boa Esperanca):")
    r = con.sql("""
        SELECT DISTINCT cod_mun, nome_municipio
        FROM base_v3
        WHERE ano_epi IN (2022, 2023)
          AND pib_source IS NULL
          AND populacao_total IS NOT NULL
        ORDER BY cod_mun
    """).df()
    if len(r) == 0:
        print("    Nenhum (100% cobertura nos 5.570 muns)")
    else:
        print(r.to_string(index=False))

    n_neg = con.sql("""
        SELECT count(*) FROM base_v3
        WHERE pib_per_capita IS NOT NULL AND pib_per_capita <= 0
    """).fetchone()[0]
    print(f"\n  pib_per_capita <= 0: {n_neg} "
          f"({'OK' if n_neg == 0 else 'ATENCAO'})")

    print("\n  [VALIDACAO CONCLUIDA]")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    sep("FASE 3 - MERGE PIB 2022-2023 (v2)")
    print(f"  Base: {BASE_PARQUET}")
    print(f"  PIB 2022-2023: {PIB_2223}")
    print(f"  Output: {OUT_PARQUET}")

    if not PIB_2223.exists():
        print(f"  [ERRO] {PIB_2223} nao encontrado")
        sys.exit(1)
    print(f"  [OK] PIB 2022-2023: "
          f"{PIB_2223.stat().st_size/1024:.0f} KB")

    if not BASE_PARQUET.exists():
        print(f"  [ERRO] {BASE_PARQUET} nao encontrado")
        sys.exit(1)
    print(f"  [OK] Base: {BASE_PARQUET.stat().st_size/1024**2:.0f} MB")

    if OUT_PARQUET.exists() and not args.dry_run:
        print(f"\n  [AVISO] {OUT_PARQUET.name} ja existe.")
        resp = input("  Sobrescrever? [s/N]: ").strip().lower()
        if resp != "s":
            print("  Abortado pelo usuario.")
            sys.exit(0)

    con = duckdb.connect()
    try:
        con.sql("SET threads=4")
        con.sql("SET memory_limit='8GB'")
    except Exception:
        pass

    sep("1. MERGE")
    merge_pib(con)

    sep("2. VALIDACAO")
    validate(con)

    sep("3. ESCRITA")
    if args.dry_run:
        print("  [DRY-RUN] Nada foi salvo.")
        return

    t0 = time.time()
    con.sql(f"COPY base_v3 TO '{OUT_PARQUET.as_posix()}' (FORMAT PARQUET)")
    dur = time.time() - t0
    size_mb = OUT_PARQUET.stat().st_size / 1024**2
    print(f"  [OK] {OUT_PARQUET} ({size_mb:.0f} MB em {dur:.1f}s)")

    sep("FIM")
    print("""
  Proximos passos:
  1. Se validacao OK: promover _v3 a base principal
     Rename-Item 'base_analitica_dengue_2000_2025.parquet' 'base_analitica_dengue_2000_2025_v2_backup.parquet'
     Rename-Item 'base_analitica_dengue_2000_2025_v3.parquet' 'base_analitica_dengue_2000_2025.parquet'
  2. Fase 2b: Hargreaves para ETo 2024-W12 a 2025-W53
""")

if __name__ == "__main__":
    main()