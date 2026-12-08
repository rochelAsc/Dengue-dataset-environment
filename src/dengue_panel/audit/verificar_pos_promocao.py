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
verificar_pos_promocao.py
=========================
Verificacao pos-promocao da base principal (apos rename _v2 -> principal).
Confirma integridade fisica, schema, sanidade epidemiologica e backup.
"""

import sys
import duckdb

MAIN = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"
BACKUP = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025_v1_backup.parquet"

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def show(con, sql, title=None, max_rows=20):
    if title:
        print(f"\n--- {title} ---")
    try:
        con.sql(sql).show(max_rows=max_rows)
    except Exception as e:
        print(f"  [ERRO] {e}")

def main():
    sep("VERIFICACAO POS-PROMOCAO")

    # 1. Arquivos existem
    print("\n1. ARQUIVOS")
    for label, p in [("principal", MAIN), ("backup", BACKUP)]:
        if p.exists():
            mb = p.stat().st_size / 1024**2
            print(f"  [OK] {label:<10} {p.name}  ({mb:.0f} MB)")
        else:
            print(f"  [MISS] {label:<10} {p.name}")
            if label == "principal":
                print("  [ERRO FATAL] Base principal nao encontrada!")
                sys.exit(1)

    # 2. Abre principal e conta linhas
    con = duckdb.connect()
    con.sql("SET threads=4")

    print("\n2. ROW COUNT")
    r = con.sql(f"""
        SELECT count(*) AS n FROM read_parquet('{MAIN.as_posix()}')
    """).fetchone()
    status = "OK" if r[0] == 7_604_415 else f"FALHOU (esperado 7.604.415)"
    print(f"  {r[0]:,} linhas -> {status}")

    # 3. Schema (colunas e tipos)
    print("\n3. SCHEMA")
    schema = con.sql(
        f"DESCRIBE SELECT * FROM read_parquet('{MAIN.as_posix()}')"
    ).fetchall()
    print(f"  Total de colunas: {len(schema)}")
    expected = 80  # 75 originais + 5 flags (incl. pib_source)
    if len(schema) == expected:
        print(f"  [OK] {expected} colunas (75 originais + 5 flags)")
    else:
        print(f"  [AVISO] Esperado {expected}, obtido {len(schema)}")

    # Verifica flags de provenance
    cols = [r[0] for r in schema]
    print("\n  Flags esperadas:")
    for flag in ["clima_source", "eto_source", "is_transition_week",
                 "sinan_status", "pib_source"]:
        if flag in cols:
            print(f"    [OK] {flag}")
        else:
            print(f"    [MISS] {flag}")

    # Verifica colunas criticas de clima
    print("\n  Colunas criticas (existencia):")
    for c in ["tmax_mean", "tmin_mean", "tmed_mean", "pr_sum",
              "rh_mean", "rs_mean", "eto_sum",
              "pr_sum_lag1", "pr_sum_lag4", "eto_sum_lag1", "eto_sum_lag4"]:
        print(f"    [{'OK' if c in cols else 'MISS'}] {c}")

    # 4. Casos confirmados
    print("\n4. CASOS CONFIRMADOS")
    r = con.sql(f"""
        SELECT SUM(casos_confirmados) FROM read_parquet('{MAIN.as_posix()}')
    """).fetchone()
    status = "OK" if r[0] == 21_587_091 else f"FALHOU (esperado 21.587.091)"
    print(f"  {r[0]:,} -> {status}")

    # 5. Sanity epidemiologico: incidencia por ano
    print("\n5. SANITY EPIDEMIOLOGICO (incidencia nacional por ano)")
    show(con, f"""
        SELECT ano_epi,
               round(SUM(casos_confirmados) * 100000.0
                     / NULLIF(SUM(populacao_total), 0), 1) AS incid_100k,
               SUM(casos_confirmados) AS casos
        FROM read_parquet('{MAIN.as_posix()}')
        WHERE ano_epi BETWEEN 2013 AND 2025
          AND populacao_total IS NOT NULL
        GROUP BY ano_epi ORDER BY ano_epi
    """)

    print("\n  Esperado (dos handoffs):")
    print("    2013: ~590/100k  |  2015: ~650/100k  |  2019: ~628/100k")
    print("    2024: ~2.829/100k (recorde historico)")

    # 6. Sanity: gradiente regional (media 2000-2025)
    print("\n6. GRADIENTE REGIONAL (media 2000-2025)")
    show(con, f"""
        SELECT regiao_sigla,
               round(AVG(incidencia_100k), 0) AS incid_media,
               count(DISTINCT uf_sigla) AS ufs
        FROM read_parquet('{MAIN.as_posix()}')
        WHERE ano_epi BETWEEN 2000 AND 2025
          AND populacao_total IS NOT NULL
          AND casos_confirmados IS NOT NULL
        GROUP BY regiao_sigla ORDER BY incid_media DESC
    """)
    print("\n  Esperado: CO > SE > S > N > NE")

    # 7. Distribuicao de nulos em colunas-chave
    print("\n7. NULOS EM COLUNAS-CHAVE")
    show(con, f"""
        SELECT
            count(*) AS total,
            sum(CASE WHEN tmax_mean IS NULL THEN 1 ELSE 0 END) AS null_tmax,
            sum(CASE WHEN pr_sum    IS NULL THEN 1 ELSE 0 END) AS null_pr,
            sum(CASE WHEN eto_sum   IS NULL THEN 1 ELSE 0 END) AS null_eto,
            sum(CASE WHEN populacao_total IS NULL THEN 1 ELSE 0 END) AS null_pop,
            sum(CASE WHEN pib_mil_reais   IS NULL THEN 1 ELSE 0 END) AS null_pib,
            sum(CASE WHEN idhm            IS NULL THEN 1 ELSE 0 END) AS null_idhm
        FROM read_parquet('{MAIN.as_posix()}')
    """)

    print("\n  Esperado:")
    print("    null_tmax ~ 0.5%  (gap BR-DWGD, coberto por NASA)")
    print("    null_pr   ~ 0.5%")
    print("    null_eto  ~ 7%    (missing_2024_2025 = 529k / 7.6M)")
    print("    null_pop  ~ 0.2%  (1999-W52 e 2026-W01)")
    print("    null_pib  ~ 22%   (2000-2001, 2024-2025)")
    print("    null_idhm ~ 0.1%")

    # 8. Backup integro
    if BACKUP.exists():
        print("\n8. BACKUP")
        try:
            r = con.sql(f"""
                SELECT count(*) FROM read_parquet('{BACKUP.as_posix()}')
            """).fetchone()
            status = "OK" if r[0] == 7_604_415 else f"AVISO ({r[0]:,})"
            print(f"  backup abre com {r[0]:,} linhas -> {status}")
            if "clima_source" in [
                c[0] for c in con.sql(
                    f"DESCRIBE SELECT * FROM read_parquet('{BACKUP.as_posix()}')"
                ).fetchall()
            ]:
                print("  [AVISO] backup ja tem clima_source (deveria ser _v1)")
            else:
                print("  [OK] backup sem flags novas (e o _v1 original)")
        except Exception as e:
            print(f"  [ERRO] backup nao abre: {e}")

    # Resumo
    sep("RESUMO")
    print("""
  Se todos os checks acima passaram:
  - A base principal esta integra e pronta para Fase 3 (PIB) e Fase 2b (Hargreaves)
  - O backup _v1 existe como ponto de restauracao
  - Proximo passo: escolher entre PIB (rapido) ou Hargreaves (complexo)
""")

if __name__ == "__main__":
    main()