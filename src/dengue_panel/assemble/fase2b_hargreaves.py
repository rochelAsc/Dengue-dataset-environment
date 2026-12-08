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
fase2b_hargreaves.py (v2)
=========================
Fase 2b: Preencher ETo com Hargreaves CALIBRADO para 2024-W12 a 2026-W01.

Etapas:
1. Calcula Ra (radiacao extraterrestre) por (muni, semana CDC) via lat
2. Calcula Hargreaves para todo o periodo 2020-W32 a 2026-W01
3. VALIDA Hargreaves raw contra BR-DWGD Zenodo (2020-W32 a 2024-W11)
4. Calibra: ETo_corr = a + b * ETo_harg (regressao linear)
5. VALIDA calibracao:
   - R², MAPE, bias pos-calibracao
   - Estabilidade temporal: treina 2020-2022, testa 2023-2024
   - Residuo por regiao (CO, SE, S, N, NE)
6. ABORTA se b fora de [0.5, 1.5] ou R² out-of-sample < 0.60
7. Aplica calibracao em missing_2024_2025 (529.245 celulas)
8. Recalcula eto_sum_lag1..4
9. Atualiza eto_source = 'hargreaves_calibrado'
10. Salva _v4.parquet

Uso:
    python fase2b_hargreaves.py --dry-run
    python fase2b_hargreaves.py
"""

import argparse
import sys
import time
from datetime import date, timedelta
import duckdb
import numpy as np
import pandas as pd

COORDS_CSV = BASE_DIR / "raw" / "climate" / "parquets" / "municipios_coords.csv"
BASE_PARQUET = BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet"
OUT_PARQUET = BASE_DIR / "interim" / "base_analitica_dengue_2000_2025_v4.parquet"

VAL_DATE_START = date(2020, 8, 2)
VAL_DATE_END = date(2024, 3, 16)
APP_DATE_START = date(2024, 3, 17)
APP_DATE_END = date(2026, 1, 3)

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

def calc_ra_mj(lat_rad, day_of_year):
    Gsc = 0.0820
    dr = 1 + 0.033 * np.cos(2 * np.pi * day_of_year / 365)
    decl = 0.409 * np.sin(2 * np.pi * day_of_year / 365 - 1.39)
    arg = np.clip(-np.tan(lat_rad) * np.tan(decl), -1.0, 1.0)
    ws = np.arccos(arg)
    Ra = (24 * 60 / np.pi) * Gsc * dr * (
        ws * np.sin(lat_rad) * np.sin(decl)
        + np.cos(lat_rad) * np.cos(decl) * np.sin(ws)
    )
    return Ra

def build_ra_weekly(coords_df, date_lookup):
    lats_rad = np.radians(coords_df["lat"].values)
    doys = date_lookup["day_of_year"].values

    print(f"  Compute Ra: {len(coords_df)} muns x {len(date_lookup)} days...")
    t0 = time.time()
    Ra = calc_ra_mj(lats_rad[:, None], doys[None, :])
    print(f"    Ra matrix: {time.time()-t0:.1f}s")

    codes = date_lookup["ano_epi"] * 100 + date_lookup["sem_epi"]
    unique_codes = np.sort(codes.unique())
    W = (codes.values[:, None] == unique_codes[None, :]).astype(float)
    print(f"  Aggregating {len(unique_codes)} weeks...")
    t0 = time.time()
    Ra_weekly = Ra @ W
    print(f"    Aggregated: {time.time()-t0:.1f}s")

    result = []
    for j, code in enumerate(unique_codes):
        ey, ew = int(code // 100), int(code % 100)
        result.append(pd.DataFrame({
            "cod_mun": coords_df["cod_mun"].values,
            "ano_epi": ey,
            "sem_epi": ew,
            "ra_mj_sum": Ra_weekly[:, j],
        }))
    result = pd.concat(result, ignore_index=True)
    print(f"  Ra weekly: {len(result):,} rows")
    return result

def fit_calibration(y_true, y_pred):
    """Regressao linear y = a + b*x. Retorna (a, b)."""
    b, a = np.polyfit(y_pred, y_true, deg=1)
    return float(a), float(b)

def apply_calibration(y_pred, a, b):
    return a + b * y_pred

def eval_metrics(y_true, y_pred, mask=None):
    """Retorna dict com r2, mape, bias, corr."""
    if mask is None:
        mask = y_true > 0.1
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
    corr = np.corrcoef(y_true, y_pred)[0, 1] if len(y_true) > 1 else 0.0
    mape = (np.mean(np.abs(y_true[mask] - y_pred[mask]) / y_true[mask]) * 100
            if mask.sum() > 0 else float("nan"))
    bias = ((y_pred.mean() - y_true.mean()) / y_true.mean() * 100
            if y_true.mean() != 0 else 0.0)
    return {"r2": r2, "corr": corr, "mape": mape, "bias": bias,
            "n": len(y_true)}

def print_metrics(label, m):
    print(f"  {label}:")
    print(f"    N     = {m['n']:,}")
    print(f"    R²    = {m['r2']:.4f}")
    print(f"    Corr  = {m['corr']:.4f}")
    print(f"    MAPE  = {m['mape']:.2f}%")
    print(f"    Bias  = {m['bias']:+.2f}%")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true",
                   help="Aplicar mesmo com estabilidade temporal baixa")
    args = p.parse_args()

    sep("FASE 2B - HARGREAVES CALIBRADO (Opcao C2)")
    print(f"  Base: {BASE_PARQUET}")
    print(f"  Coords: {COORDS_CSV}")
    print(f"  Output: {OUT_PARQUET}")
    print(f"  Validacao: {VAL_DATE_START} a {VAL_DATE_END}")
    print(f"  Aplicacao: {APP_DATE_START} a {APP_DATE_END}")

    for fp in [COORDS_CSV, BASE_PARQUET]:
        if not fp.exists():
            print(f"  [ERRO] {fp} nao existe")
            sys.exit(1)
    print(f"  [OK] Coords: {COORDS_CSV.stat().st_size} bytes")
    print(f"  [OK] Base: {BASE_PARQUET.stat().st_size/1024**2:.0f} MB")

    # 1. Coords
    sep("1. COORDENADAS")
    coords = pd.read_csv(COORDS_CSV)
    coords["cod_mun"] = coords["cod_mun"].astype(str).str.zfill(7)
    print(f"  {len(coords)} muns, lat [{coords['lat'].min():.1f}, "
          f"{coords['lat'].max():.1f}]")

    # 2. Date lookup
    sep("2. DATE LOOKUP CDC")
    all_dates = pd.date_range(VAL_DATE_START, APP_DATE_END, freq="D")
    lookup = pd.DataFrame({
        "date": all_dates,
        "day_of_year": all_dates.dayofyear,
    })
    ey_ew = [cdc_epiweek(d.date()) for d in all_dates]
    lookup["ano_epi"] = [x[0] for x in ey_ew]
    lookup["sem_epi"] = [x[1] for x in ey_ew]
    n_weeks = lookup[["ano_epi", "sem_epi"]].drop_duplicates().shape[0]
    print(f"  {len(lookup)} days, {n_weeks} CDC weeks")

    # 3. Ra
    sep("3. CALCULO DE Ra")
    ra_df = build_ra_weekly(coords, lookup)
    print(f"\n  Ra (MJ/m2/semana) amostra:")
    print(ra_df.groupby(["ano_epi", "sem_epi"])["ra_mj_sum"].agg(
        ["min", "mean", "max"]).head(3).to_string())

    # 4. Hargreaves
    con = duckdb.connect()
    try:
        con.sql("SET threads=4")
        con.sql("SET memory_limit='8GB'")
    except Exception:
        pass
    con.register("ra_weekly", ra_df)

    sep("4. CALCULO DE HARGREAVES")
    con.sql(f"""
    CREATE OR REPLACE TABLE base_h AS
    SELECT
        b.cod_mun, b.ano_epi, b.sem_epi,
        b.tmax_mean, b.tmin_mean, b.tmed_mean,
        b.eto_sum, b.eto_source,
        b.regiao_sigla,
        r.ra_mj_sum,
        CASE
            WHEN b.tmax_mean IS NOT NULL
                 AND b.tmin_mean IS NOT NULL
                 AND b.tmed_mean IS NOT NULL
                 AND r.ra_mj_sum IS NOT NULL
                 AND b.tmax_mean - b.tmin_mean > 0
                THEN 0.0023
                     * (b.tmed_mean + 17.8)
                     * SQRT(b.tmax_mean - b.tmin_mean)
                     * (r.ra_mj_sum / 2.45)
            ELSE NULL
        END AS eto_hargreaves
    FROM read_parquet('{BASE_PARQUET.as_posix()}') b
    LEFT JOIN ra_weekly r
      ON b.cod_mun = r.cod_mun
      AND b.ano_epi = r.ano_epi
      AND b.sem_epi = r.sem_epi
    WHERE (b.ano_epi > 2020 OR (b.ano_epi = 2020 AND b.sem_epi >= 32))
      AND (b.ano_epi < 2026 OR (b.ano_epi = 2026 AND b.sem_epi <= 1))
    """)
    n = con.sql("SELECT count(*) FROM base_h").fetchone()[0]
    print(f"  base_h: {n:,} linhas")

    print("\n  Rows sem Ra (semana CDC nao existe):")
    print(con.sql("""
        SELECT ano_epi, sem_epi, count(*) AS n
        FROM base_h WHERE ra_mj_sum IS NULL
        GROUP BY ano_epi, sem_epi ORDER BY ano_epi, sem_epi
    """).df().to_string(index=False))

    # 5. Validacao raw + calibracao
    sep("5. VALIDACAO HARGREAVES RAW")
    df_val = con.sql("""
        SELECT eto_sum, eto_hargreaves, ano_epi, sem_epi,
               cod_mun, regiao_sigla
        FROM base_h
        WHERE eto_source = 'brdwgd_zenodo'
          AND eto_sum IS NOT NULL
          AND eto_hargreaves IS NOT NULL
    """).df()
    y_true = df_val["eto_sum"].values
    y_pred_raw = df_val["eto_hargreaves"].values

    m_raw = eval_metrics(y_true, y_pred_raw)
    print_metrics("RAW", m_raw)

    sep("6. CALIBRACAO AFIM")
    a, b = fit_calibration(y_true, y_pred_raw)
    print(f"  ETo_corrigido = {a:+.4f} + {b:.4f} * ETo_hargreaves")

    # Sanity: b entre 0.5 e 1.5
    if not (0.5 < b < 1.5):
        print(f"\n  [ERRO] Coeficiente b={b:.3f} fora de [0.5, 1.5].")
        print(f"  Isso sugere bug na formula ou unidade. ABORTANDO.")
        sys.exit(1)

    y_pred_cal = apply_calibration(y_pred_raw, a, b)
    m_cal = eval_metrics(y_true, y_pred_cal)
    print_metrics("CALIBRADO (full)", m_cal)

    # 6b. Estabilidade temporal: treina 2020-2022, testa 2023-2024
    sep("6B. ESTABILIDADE TEMPORAL (out-of-sample)")
    anos = df_val["ano_epi"].values
    train_mask = anos <= 2022
    test_mask = anos >= 2023
    if train_mask.sum() > 100 and test_mask.sum() > 100:
        a_tr, b_tr = fit_calibration(y_true[train_mask],
                                     y_pred_raw[train_mask])
        y_test_cal = apply_calibration(y_pred_raw[test_mask],
                                       a_tr, b_tr)
        m_oos = eval_metrics(y_true[test_mask], y_test_cal)
        print(f"  Treino: 2020-2022 (n={train_mask.sum():,})")
        print(f"  Coefs de treino: a={a_tr:+.4f}, b={b_tr:.4f}")
        print(f"  Teste: 2023-2024 (n={test_mask.sum():,})")
        print_metrics("OOS", m_oos)
        if m_oos["r2"] < 0.60:
            print(f"\n  [ERRO] R² out-of-sample = {m_oos['r2']:.3f} < 0.60.")
            print(f"  Calibracao instavel temporalmente. ABORTANDO.")
            if not args.force:
                sys.exit(1)
            else:
                print(f"  [FORCE] Prosseguindo mesmo com R² baixo.")
    else:
        print("  [AVISO] Amostras insuficientes para split temporal.")

    # 6c. Residuo por regiao
    sep("6C. RESIDUO POR REGIAO (pos-calibracao global)")
    df_val["y_cal"] = y_pred_cal
    for reg in ["CO", "SE", "S", "N", "NE"]:
        m = df_val["regiao_sigla"] == reg
        if m.sum() < 100:
            continue
        r2_r = eval_metrics(y_true[m], y_pred_cal[m], mask=y_true[m] > 0.1)
        print(f"  {reg}: n={m.sum():>10,}  R²={r2_r['r2']:.4f}  "
              f"MAPE={r2_r['mape']:5.1f}%  Bias={r2_r['bias']:+.1f}%")

    # 7. Aplicacao
    sep("7. APLICACAO")
    con.sql(f"""
    CREATE OR REPLACE TABLE base_v4 AS
    SELECT
        b.cod_mun, b.ano_epi, b.sem_epi,
        b.casos_notificados, b.casos_confirmados, b.casos_descartados,
        b.obitos_dengue, b.obitos_outras, b.hospitalizados,
        b.casos_sexo_fem, b.casos_sexo_ign, b.casos_sexo_mas,
        b.casos_idade_1_4, b.casos_idade_10_14, b.casos_idade_15_19,
        b.casos_idade_20_29, b.casos_idade_30_39, b.casos_idade_40_49,
        b.casos_idade_5_9, b.casos_idade_50_59, b.casos_idade_60_69,
        b.casos_idade_70_79, b.casos_idade_80mais, b.casos_idade_menor1,
        b.tmax_mean, b.tmin_mean, b.tmed_mean,
        b.pr_sum, b.rh_mean, b.rs_mean,
        COALESCE(b.eto_sum, {a:.6f} + {b:.6f} * h.eto_hargreaves) AS eto_sum,
        b.n_dias, b.n_dias_tmax, b.n_dias_pr,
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
        b.clima_source,
        CASE
            WHEN h.eto_hargreaves IS NOT NULL
                 AND b.eto_sum IS NULL
                 AND b.eto_source LIKE 'missing_%'
                THEN 'hargreaves_calibrado'
            ELSE b.eto_source
        END AS eto_source,
        b.is_transition_week,
        b.sinan_status,
        b.pib_source
    FROM read_parquet('{BASE_PARQUET.as_posix()}') b
    LEFT JOIN base_h h
      ON b.cod_mun = h.cod_mun
      AND b.ano_epi = h.ano_epi
      AND b.sem_epi = h.sem_epi
    """)
    n = con.sql("SELECT count(*) FROM base_v4").fetchone()[0]
    print(f"  base_v4: {n:,} linhas")

    # 8. Recalcular lags
    sep("8. RECALCULAR LAGS")
    lag_cols = [f"{v}_lag{n}" for v in LAG_VARS for n in LAG_NS]
    exclude_str = ", ".join(lag_cols)
    lag_exprs = ",\n        ".join([
        f"LAG({v}, {n}) OVER w AS {v}_lag{n}"
        for v in LAG_VARS for n in LAG_NS
    ])
    con.sql(f"""
    CREATE OR REPLACE TABLE base_v4_final AS
    SELECT
        * EXCLUDE ({exclude_str}),
        {lag_exprs}
    FROM base_v4
    WINDOW w AS (PARTITION BY cod_mun ORDER BY ano_epi, sem_epi)
    """)
    n = con.sql("SELECT count(*) FROM base_v4_final").fetchone()[0]
    print(f"  base_v4_final: {n:,} linhas")
    con.sql("DROP TABLE base_v4")

    # 9. Validacao final
    sep("9. VALIDACAO FINAL")
    r = con.sql("""
        SELECT
            count(*) AS n,
            sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END) AS null_eto
        FROM base_v4_final
    """).fetchone()
    print(f"  Rows: {r[0]:,}, null_eto: {r[1]:,}")

    print("\n  Distribuicao eto_source:")
    for src, n in con.sql("""
        SELECT eto_source, count(*) AS n
        FROM base_v4_final
        GROUP BY eto_source ORDER BY n DESC
    """).fetchall():
        print(f"    {src:<25} {n:>12,}")

    print("\n  Nulos por eto_source:")
    for src, n_tot, n_null in con.sql("""
        SELECT eto_source, count(*) AS n,
               sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END) AS n_null
        FROM base_v4_final GROUP BY eto_source ORDER BY eto_source
    """).fetchall():
        pct = 100 * n_null / n_tot if n_tot else 0
        print(f"    {src:<25} total={n_tot:>10,} null={n_null:>10,} ({pct:.1f}%)")

    # Sanity: casos e row count
    r = con.sql("""
        SELECT count(*), sum(casos_confirmados) FROM base_v4_final
    """).fetchone()
    print(f"\n  Row count: {r[0]:,} -> "
          f"{'OK' if r[0] == 7_604_415 else 'FALHOU'}")
    print(f"  Casos: {r[1]:,} -> "
          f"{'OK' if r[1] == 21_587_091 else 'FALHOU'}")

    # 10. Escrita
    sep("10. ESCRITA")
    if args.dry_run:
        print("  [DRY-RUN] Nada foi salvo.")
        print("\n  Para aplicar: python fase2b_hargreaves.py")
        return

    t0 = time.time()
    con.sql(f"COPY base_v4_final TO '{OUT_PARQUET.as_posix()}' "
            f"(FORMAT PARQUET)")
    dur = time.time() - t0
    mb = OUT_PARQUET.stat().st_size / 1024**2
    print(f"  [OK] {OUT_PARQUET} ({mb:.0f} MB em {dur:.1f}s)")

    sep("FIM")
    print(f"""
  Resumo da calibracao:
    a = {a:+.4f}
    b = {b:.4f}
    R² raw       = {m_raw['r2']:.4f}
    R² calibrado = {m_cal['r2']:.4f}
    MAPE raw       = {m_raw['mape']:.2f}%
    MAPE calibrado = {m_cal['mape']:.2f}%
    Bias raw       = {m_raw['bias']:+.2f}%
    Bias calibrado = {m_cal['bias']:+.2f}%

  Documentar em Materiais e Metodos:
    "ETo para 2024-W12 a 2026-W01 foi estimado por Hargreaves
     calibrado por regressao linear contra BR-DWGD no periodo
     de sobreposicao (2020-W32 a 2024-W11, n=1.051.407).
     Coeficientes: a={a:.4f}, b={b:.4f}. R² pos-calibracao={m_cal['r2']:.3f}."

  Proximos passos:
  1. Se validacao OK: promover _v4 a base principal
  2. Base completa e pronta para analise/modelagem
""")

if __name__ == "__main__":
    main()