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
fase2_merge_brdwgd.py (v2.2)
============================
Fase 2: Merge do BR-DWGD Zenodo (2020-W32 a 2024-W11) na base analitica.

Correcoes v2.2:
- eto_source: separa 'missing_2024_2025' (Hargreaves vai preencher)
  de 'missing_brdwgd_gap' (8 muns sem Zenodo + 2023-W53).
- validate(): checa 'unknown' como erro; valida prefixo 'missing_*'.

Uso:
    python fase2_merge_brdwgd.py --dry-run
    python fase2_merge_brdwgd.py
"""

import argparse
import sys
import time
from datetime import date, timedelta
from functools import reduce
import duckdb
import pandas as pd

# ------------------------------------------------------------
# Configuracao
# ------------------------------------------------------------
BRDWGD_DIR = BASE_DIR / "raw" / "climate" / "brdwgd_zenodo"
BASE_PARQUET = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"
OUT_PARQUET = BASE_DIR / "interim" / "base_analitica_dengue_2000_2025_v2.parquet"
INTERMEDIATE = BASE_DIR / "interim" / "brdwgd_semanal_2020_2024.parquet"

DATE_START = date(2020, 8, 2)   # inicio 2020-W32
DATE_END = date(2024, 3, 16)    # fim 2024-W11

EXCLUDE_MUNS = (4300001, 4300002)

VARS = {
    "tmax_mean": ("Tmax_3.2.3.parquet", "Tmax_3.2.3_mean", "AVG"),
    "tmin_mean": ("Tmin_3.2.3.parquet", "Tmin_3.2.3_mean", "AVG"),
    "pr_sum":    ("pr_3.2.3.parquet",   "pr_3.2.3_mean",   "SUM"),
    "rh_mean":   ("RH_3.2.3.parquet",   "RH_3.2.3_mean",   "AVG"),
    "rs_mean":   ("Rs_3.2.3.parquet",   "Rs_3.2.3_mean",   "AVG"),
    "eto_sum":   ("ETo_3.2.3.parquet",  "ETo_3.2.3_mean",  "SUM"),
}

LAG_VARS = ["tmax_mean", "tmin_mean", "tmed_mean",
            "pr_sum", "rh_mean", "eto_sum"]
LAG_NS = [1, 2, 3, 4]

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def cdc_epiweek(d):
    dow = (d.weekday() + 1) % 7
    thursday = d + timedelta(days=4 - dow)
    epi_year = thursday.year
    jan1 = date(epi_year, 1, 1)
    dow_jan1 = (jan1.weekday() + 1) % 7
    first_thu = jan1 + timedelta(days=(4 - dow_jan1) % 7)
    epi_week = ((thursday - first_thu).days // 7) + 1
    return epi_year, epi_week

def build_date_lookup():
    rows = []
    d = DATE_START
    while d <= DATE_END:
        ey, ew = cdc_epiweek(d)
        rows.append((d, ey, ew))
        d += timedelta(days=1)
    df = pd.DataFrame(rows, columns=["date", "ano_epi", "sem_epi"])
    df["date"] = pd.to_datetime(df["date"])
    print(f"  Date lookup: {len(df)} dias")
    n_weeks = df[["ano_epi", "sem_epi"]].drop_duplicates().shape[0]
    print(f"  Semanas (ano_epi, sem_epi): {n_weeks}")
    print(f"  Range: {df['date'].min()} a {df['date'].max()}")
    dist = df.groupby(["ano_epi", "sem_epi"]).size().value_counts().to_dict()
    print(f"  Distribuicao dias/semana: {dist}")
    if set(dist.keys()) - {7}:
        print(f"  [AVISO] Semanas com != 7 dias detectadas!")
    return df

def aggregate_brdwgd(con, lookup_df):
    con.register("epi_lookup", lookup_df)
    print(f"  epi_lookup registrado: {len(lookup_df)} linhas")

    results = []
    for col_out, (fname, name_filter, agg) in VARS.items():
        fpath = (BRDWGD_DIR / fname).as_posix()
        print(f"\n  Agregando {col_out} ({name_filter}, {agg})...")
        t0 = time.time()
        agg_expr = "AVG" if agg == "AVG" else "SUM"

        sql = f"""
        SELECT
            code_muni,
            l.ano_epi,
            l.sem_epi,
            {agg_expr}(CAST(d.value AS DOUBLE)) AS {col_out},
            COUNT(d.value) AS n_dias_{col_out}
        FROM read_parquet('{fpath}') d
        JOIN epi_lookup l ON d.date = CAST(l.date AS DATE)
        WHERE d.name = '{name_filter}'
          AND code_muni NOT IN {EXCLUDE_MUNS}
        GROUP BY code_muni, l.ano_epi, l.sem_epi
        """
        df = con.sql(sql).df()
        dur = time.time() - t0
        print(f"    {len(df):,} linhas, {df['code_muni'].nunique()} muns, "
              f"{dur:.1f}s")
        results.append(df)

    print("\n  Merge das 6 variaveis...")
    merged = reduce(
        lambda a, b: a.merge(b, on=["code_muni", "ano_epi", "sem_epi"],
                             how="outer"),
        results,
    )
    print(f"  Shape wide: {merged.shape}")

    dup = merged.duplicated(subset=["code_muni", "ano_epi", "sem_epi"]).sum()
    if dup > 0:
        print(f"  [ERRO FATAL] {dup} duplicatas em (cod_mun, ano, sem)!")
        sys.exit(1)
    print(f"  [OK] Sem duplicatas em (cod_mun, ano_epi, sem_epi)")

    merged["tmed_mean"] = (merged["tmax_mean"] + merged["tmin_mean"]) / 2.0

    merged["n_dias_tmax"] = merged["n_dias_tmax_mean"].fillna(0).astype(int)
    merged["n_dias_pr"] = merged["n_dias_pr_sum"].fillna(0).astype(int)
    merged["n_dias"] = (merged[["n_dias_tmax", "n_dias_pr"]]
                        .max(axis=1).astype(int))

    merged["cod_mun"] = merged["code_muni"].astype(str).str.zfill(7)
    merged = merged.drop(columns=["code_muni"])

    drop_cols = [c for c in merged.columns
                 if c.startswith("n_dias_")
                 and c not in ("n_dias", "n_dias_tmax", "n_dias_pr")]
    merged = merged.drop(columns=drop_cols)

    print(f"  Colunas finais: {list(merged.columns)}")
    print(f"  Muns unicos: {merged['cod_mun'].nunique()}")
    print(f"  Semanas unicas: {merged[['ano_epi','sem_epi']]
                                 .drop_duplicates().shape[0]}")
    if merged["cod_mun"].nunique() != 5565:
        print(f"  [AVISO] Esperado 5565 muns, obtido "
              f"{merged['cod_mun'].nunique()}")
    return merged

def merge_with_base(con, brdwgd_df):
    brdwgd_df = brdwgd_df.copy()
    brdwgd_df["ano_epi"] = brdwgd_df["ano_epi"].astype(int)
    brdwgd_df["sem_epi"] = brdwgd_df["sem_epi"].astype(int)
    con.register("brdwgd_weekly", brdwgd_df)
    print(f"  brdwgd_weekly registrado: {len(brdwgd_df):,} linhas")

    sql = f"""
    CREATE OR REPLACE TABLE base_v2 AS
    SELECT
        b.cod_mun, b.ano_epi, b.sem_epi,
        b.casos_notificados, b.casos_confirmados, b.casos_descartados,
        b.obitos_dengue, b.obitos_outras, b.hospitalizados,
        b.casos_sexo_fem, b.casos_sexo_ign, b.casos_sexo_mas,
        b.casos_idade_1_4, b.casos_idade_10_14, b.casos_idade_15_19,
        b.casos_idade_20_29, b.casos_idade_30_39, b.casos_idade_40_49,
        b.casos_idade_5_9, b.casos_idade_50_59, b.casos_idade_60_69,
        b.casos_idade_70_79, b.casos_idade_80mais, b.casos_idade_menor1,
        COALESCE(d.tmax_mean, b.tmax_mean) AS tmax_mean,
        COALESCE(d.tmin_mean, b.tmin_mean) AS tmin_mean,
        COALESCE(d.tmed_mean, b.tmed_mean) AS tmed_mean,
        COALESCE(d.pr_sum, b.pr_sum)       AS pr_sum,
        COALESCE(d.rh_mean, b.rh_mean)     AS rh_mean,
        COALESCE(d.eto_sum, b.eto_sum)     AS eto_sum,
        COALESCE(d.rs_mean, b.rs_mean)     AS rs_mean,
        COALESCE(d.n_dias, b.n_dias)           AS n_dias,
        COALESCE(d.n_dias_tmax, b.n_dias_tmax) AS n_dias_tmax,
        COALESCE(d.n_dias_pr, b.n_dias_pr)     AS n_dias_pr,
        b.tmax_mean_lag1, b.tmax_mean_lag2, b.tmax_mean_lag3, b.tmax_mean_lag4,
        b.tmin_mean_lag1, b.tmin_mean_lag2, b.tmin_mean_lag3, b.tmin_mean_lag4,
        b.tmed_mean_lag1, b.tmed_mean_lag2, b.tmed_mean_lag3, b.tmed_mean_lag4,
        b.pr_sum_lag1, b.pr_sum_lag2, b.pr_sum_lag3, b.pr_sum_lag4,
        b.rh_mean_lag1, b.rh_mean_lag2, b.rh_mean_lag3, b.rh_mean_lag4,
        b.eto_sum_lag1, b.eto_sum_lag2, b.eto_sum_lag3, b.eto_sum_lag4,
        b.populacao_total, b.pib_mil_reais, b.idhm, b.gini, b.area_km2,
        b.densidade_hab_km2,
        b.nome_municipio, b.uf_sigla, b.uf_nome, b.regiao_sigla, b.regiao_nome,
        b.cod_mesorregiao, b.nome_mesorregiao,
        b.cod_microrregiao, b.nome_microrregiao,
        b.incidencia_100k, b.pib_per_capita,
        CASE
            WHEN d.pr_sum IS NOT NULL THEN 'brdwgd_zenodo'
            WHEN b.ano_epi < 2020
                 OR (b.ano_epi = 2020 AND b.sem_epi < 32)
                 THEN 'brdwgd_original'
            ELSE 'nasa_power'
        END AS clima_source,
        -- v2.2: distingue missing_2024_2025 (Hargreaves) de missing_brdwgd_gap
        CASE
            WHEN d.eto_sum IS NOT NULL THEN 'brdwgd_zenodo'
            WHEN b.ano_epi < 2020
                 OR (b.ano_epi = 2020 AND b.sem_epi < 32)
                 THEN 'brdwgd_original'
            WHEN b.ano_epi > 2024
                 OR (b.ano_epi = 2024 AND b.sem_epi > 11)
                 THEN 'missing_2024_2025'
            ELSE 'missing_brdwgd_gap'
        END AS eto_source,
        CASE
            WHEN (b.ano_epi = 1999 AND b.sem_epi = 52)
              OR (b.ano_epi = 2026 AND b.sem_epi = 1) THEN TRUE
            ELSE FALSE
        END AS is_transition_week,
        CASE
            WHEN b.ano_epi = 2025 THEN 'provisional'
            WHEN b.ano_epi BETWEEN 2000 AND 2024 THEN 'consolidated'
            ELSE NULL
        END AS sinan_status
    FROM read_parquet('{BASE_PARQUET.as_posix()}') b
    LEFT JOIN brdwgd_weekly d
      ON b.cod_mun = d.cod_mun
      AND b.ano_epi = d.ano_epi
      AND b.sem_epi = d.sem_epi
    """
    t0 = time.time()
    con.sql(sql)
    dur = time.time() - t0
    n = con.sql("SELECT count(*) FROM base_v2").fetchone()[0]
    print(f"  base_v2 criada: {n:,} linhas ({dur:.1f}s)")
    if n != 7604415:
        print(f"  [AVISO] Esperado 7.604.415, obtido {n:,}")

def recalc_lags(con):
    lag_cols_to_exclude = []
    lag_exprs = []
    for var in LAG_VARS:
        for n in LAG_NS:
            col = f"{var}_lag{n}"
            lag_cols_to_exclude.append(col)
            lag_exprs.append(f"LAG({var}, {n}) OVER w AS {col}")

    exclude_str = ", ".join(lag_cols_to_exclude)
    exprs_str = ",\n        ".join(lag_exprs)

    sql = f"""
    CREATE OR REPLACE TABLE base_v2_final AS
    SELECT
        * EXCLUDE ({exclude_str}),
        {exprs_str}
    FROM base_v2
    WINDOW w AS (PARTITION BY cod_mun ORDER BY ano_epi, sem_epi)
    """
    t0 = time.time()
    con.sql(sql)
    dur = time.time() - t0
    n = con.sql("SELECT count(*) FROM base_v2_final").fetchone()[0]
    print(f"  base_v2_final criada: {n:,} linhas ({dur:.1f}s)")

    con.sql("DROP TABLE base_v2")
    print(f"  base_v2 liberada da memoria")

def validate(con):
    sep("VALIDACAO")

    r = con.sql(f"""
        SELECT
            (SELECT count(*) FROM base_v2_final) AS v2,
            (SELECT count(*) FROM read_parquet('{BASE_PARQUET.as_posix()}'))
                AS v1
    """).fetchone()
    status = "OK" if r[0] == r[1] else "FALHOU"
    print(f"  Row count: v2={r[0]:,} v1={r[1]:,} -> {status}")

    r = con.sql(f"""
        SELECT
            (SELECT SUM(casos_confirmados) FROM base_v2_final) AS v2,
            (SELECT SUM(casos_confirmados)
             FROM read_parquet('{BASE_PARQUET.as_posix()}')) AS v1
    """).fetchone()
    status = "OK" if r[0] == r[1] else "FALHOU"
    print(f"  Casos confirmados: v2={r[0]:,} v1={r[1]:,} -> {status}")

    print("\n  Distribuicao clima_source:")
    for src, n in con.sql("""
        SELECT clima_source, count(*) AS n FROM base_v2_final
        GROUP BY clima_source ORDER BY n DESC
    """).fetchall():
        print(f"    {src}: {n:,}")

    print("\n  Distribuicao eto_source:")
    for src, n in con.sql("""
        SELECT eto_source, count(*) AS n FROM base_v2_final
        GROUP BY eto_source ORDER BY n DESC
    """).fetchall():
        print(f"    {src}: {n:,}")

    # v2.2: 'unknown' e erro; 'missing_*' deve ser 100% NULL
    print("\n  Consistencia eto_source vs eto_sum:")
    n_unknown = 0
    for src, n_tot, n_null in con.sql("""
        SELECT eto_source,
               count(*) AS n,
               sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END) AS n_null
        FROM base_v2_final
        GROUP BY eto_source ORDER BY eto_source
    """).fetchall():
        pct = 100 * n_null / n_tot if n_tot else 0
        flag = ""
        if src == "unknown":
            flag = " [ERRO: nao esperado]"
            n_unknown += n_tot
        elif src.startswith("missing"):
            if pct < 99.9:
                flag = " [AVISO: esperado 100% NULL]"
        elif src == "brdwgd_zenodo":
            if pct > 0:
                flag = " [AVISO: esperado 0% NULL]"
        elif src == "brdwgd_original":
            pass  # 0.8% NULL esperado (gap ETo pre-2020-08)
        print(f"    {src:<22} total={n_tot:>10,}  "
              f"null={n_null:>10,} ({pct:.1f}%){flag}")

    if n_unknown > 0:
        print(f"\n  [ERRO] {n_unknown} celulas com eto_source='unknown'!")
    else:
        print(f"\n  [OK] Nenhuma celula com eto_source='unknown'")

    print("\n  Spot check: pr_sum 2022 (SP, Manaus, POA)")
    print(f"  {'Mun':<10} {'v1 (NASA)':>12} {'v2 (BR-DWGD)':>15} {'ratio':>8}")
    for mun in ["3550308", "1302603", "4314902"]:
        v1 = con.sql(f"""
            SELECT round(AVG(pr_sum), 2)
            FROM read_parquet('{BASE_PARQUET.as_posix()}')
            WHERE cod_mun = '{mun}' AND ano_epi = 2022
        """).fetchone()[0]
        v2 = con.sql(f"""
            SELECT round(AVG(pr_sum), 2)
            FROM base_v2_final
            WHERE cod_mun = '{mun}' AND ano_epi = 2022
        """).fetchone()[0]
        ratio = (v2 / v1) if (v1 and v2) else 0
        print(f"  {mun:<10} {v1:>12} {v2:>15} {ratio:>8.3f}")

    print("\n  Verificacao lag: 2022-W01 lag1 vs 2021-W52 pr_sum (SP)")
    r = con.sql("""
        SELECT
            (SELECT pr_sum FROM base_v2_final
             WHERE cod_mun='3550308' AND ano_epi=2021 AND sem_epi=52)
                AS lag_source,
            (SELECT pr_sum_lag1 FROM base_v2_final
             WHERE cod_mun='3550308' AND ano_epi=2022 AND sem_epi=1)
                AS lag_value
    """).fetchone()
    status = "OK" if (r[0] is not None and r[1] is not None
                      and abs(r[0] - r[1]) < 0.01) else "FALHOU"
    print(f"    pr_sum 2021-W52 = {r[0]}")
    print(f"    pr_sum_lag1 2022-W01 = {r[1]}")
    print(f"    -> {status}")

    print("\n  Municipios sem BR-DWGD (devem manter NASA):")
    muns_missing = ["1504752", "4212650", "4220000",
                    "4314548", "5006275", "5101837"]
    for mun in muns_missing:
        n_brdwgd = con.sql(f"""
            SELECT count(*) FROM base_v2_final
            WHERE cod_mun = '{mun}' AND clima_source = 'brdwgd_zenodo'
        """).fetchone()[0]
        status = "OK" if n_brdwgd == 0 else f"FALHOU ({n_brdwgd} zenodo)"
        print(f"    {mun}: {status}")

    # v2.2: check 2023-W53 (nenhuma fonte cobre ETo)
    r = con.sql("""
        SELECT eto_source, count(*) AS n
        FROM base_v2_final
        WHERE ano_epi = 2023 AND sem_epi = 53
        GROUP BY eto_source
    """).fetchall()
    print("\n  2023-W53 (nenhuma fonte cobre ETo):")
    for src, n in r:
        print(f"    {src}: {n:,}")

    print("\n  [VALIDACAO CONCLUIDA]")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--skip-intermediate", action="store_true")
    args = p.parse_args()

    sep("FASE 2 - MERGE BR-DWGD ZENODO (v2.2)")
    print(f"  Base: {BASE_PARQUET}")
    print(f"  Output: {OUT_PARQUET}")
    print(f"  Periodo: {DATE_START} a {DATE_END}")

    for col, (fname, _, _) in VARS.items():
        fpath = BRDWGD_DIR / fname
        if not fpath.exists():
            print(f"  [ERRO] Faltando: {fpath}")
            sys.exit(1)
        print(f"  [OK] {fname}")

    if not BASE_PARQUET.exists():
        print(f"  [ERRO] Base nao encontrada: {BASE_PARQUET}")
        sys.exit(1)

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

    sep("1. DATE LOOKUP CDC")
    lookup_df = build_date_lookup()

    sep("2. AGREGACAO BR-DWGD -> SEMANAL")
    brdwgd_weekly = aggregate_brdwgd(con, lookup_df)

    if not args.skip_intermediate and not args.dry_run:
        brdwgd_weekly.to_parquet(INTERMEDIATE, index=False)
        print(f"\n  [OK] Intermediario: {INTERMEDIATE}")

    sep("3. MERGE COM A BASE")
    merge_with_base(con, brdwgd_weekly)

    sep("4. RECALCULAR LAGS")
    recalc_lags(con)

    sep("5. VALIDACAO")
    validate(con)

    sep("6. ESCRITA")
    if args.dry_run:
        print("  [DRY-RUN] Nada foi salvo.")
        return

    t0 = time.time()
    con.sql(f"COPY base_v2_final TO '{OUT_PARQUET.as_posix()}' "
            f"(FORMAT PARQUET)")
    dur = time.time() - t0
    size_mb = OUT_PARQUET.stat().st_size / 1024**2
    print(f"  [OK] {OUT_PARQUET} ({size_mb:.0f} MB em {dur:.1f}s)")

    sep("FIM")
    print("""
  Proximos passos:
  1. Revisar validacao acima (procurar 'unknown' e avisos)
  2. Se OK, backup _v1 e promover _v2 a base principal
  3. Fase 2b: Hargreaves para ETo 2024-W12 a 2025-W53
     (preenche eto_source='missing_2024_2025')
  4. Fase 3: merge PIB 2022-2023 + coluna pib_source
""")

if __name__ == "__main__":
    main()