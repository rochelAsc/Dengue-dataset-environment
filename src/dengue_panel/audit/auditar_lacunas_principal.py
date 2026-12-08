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
Read-only gap audit of the principal analytic parquet (DuckDB aggregates).

Does NOT mutate data. Streams SQL over read_parquet (not a full pandas load).

Usage:
  python auditar_lacunas_principal.py
  python auditar_lacunas_principal.py --json out.json
  python auditar_lacunas_principal.py --md out.md
"""
import argparse
import json
import sys
import duckdb

EXPECTED_NCOLS = 80
EXPECTED_NROWS = 7_604_415
EXPECTED_CASOS = 21_587_091
EXPECTED_NMUN = 5_571

# Doc 00 §6 expected lacuna cells (approximate targets)
DOC_ETO_NULL_CELLS = 58_347
DOC_ETO_NULL_PCT = 0.77
DOC_PIB_NULL_CELLS = 1_191_654
DOC_PIB_NULL_PCT = 15.7
DOC_IDHM_NULL_CELLS = 20_683

TOL_PCT = 0.15  # relative tolerance for "matches doc" on cell counts
TOL_ABS_SMALL = 500  # absolute slack for small counts


def qpath(p: Path) -> str:
    return p.as_posix().replace("'", "''")


def classify_count(obs: int, expected: int, label: str) -> dict:
    if expected == 0:
        status = "confirmed" if obs == 0 else "mismatch"
    else:
        rel = abs(obs - expected) / expected
        status = "confirmed" if rel <= TOL_PCT or abs(obs - expected) <= TOL_ABS_SMALL else "mismatch"
    return {
        "test": label,
        "observed": obs,
        "expected": expected,
        "status": status,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", type=Path, help="Write full JSON report")
    ap.add_argument("--md", type=Path, help="Write markdown report")
    args = ap.parse_args()

    if not PRINCIPAL.exists():
        print(f"ERROR: missing {PRINCIPAL}", file=sys.stderr)
        return 1

    con = duckdb.connect()
    con.execute("SET threads TO 4")
    src = qpath(PRINCIPAL)
    report: dict = {"principal": str(PRINCIPAL), "method": "duckdb read_parquet aggregates"}

    # --- 1. Integrity ---
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{src}')").fetchall()]
    nrows, nmun, nkeys, casos = con.execute(
        f"""
        SELECT
          count(*)::BIGINT,
          count(DISTINCT cod_mun)::BIGINT,
          count(DISTINCT (cod_mun, ano_epi, sem_epi))::BIGINT,
          coalesce(sum(casos_confirmados), 0)::BIGINT
        FROM read_parquet('{src}')
        """
    ).fetchone()

    integrity = {
        "ncols": {"observed": len(cols), "expected": EXPECTED_NCOLS, "ok": len(cols) == EXPECTED_NCOLS},
        "nrows": {"observed": nrows, "expected": EXPECTED_NROWS, "ok": nrows == EXPECTED_NROWS},
        "n_municipios": {"observed": nmun, "expected": EXPECTED_NMUN, "ok": nmun == EXPECTED_NMUN},
        "unique_keys": {"observed": nkeys, "nrows": nrows, "ok": nkeys == nrows},
        "sum_casos_confirmados": {
            "observed": casos,
            "expected": EXPECTED_CASOS,
            "ok": casos == EXPECTED_CASOS,
        },
        "columns": cols,
    }
    report["integrity"] = integrity

    # --- 2. Null profile ---
    null_exprs = ",\n".join(
        f"sum(CASE WHEN \"{c}\" IS NULL THEN 1 ELSE 0 END)::BIGINT AS \"{c}\"" for c in cols
    )
    null_row = con.execute(
        f"SELECT {null_exprs} FROM read_parquet('{src}')"
    ).fetchone()
    null_profile = []
    for c, nnull in zip(cols, null_row):
        pct = 100.0 * nnull / nrows if nrows else 0.0
        null_profile.append({"column": c, "nulls": int(nnull), "null_pct": round(pct, 4)})
    null_profile.sort(key=lambda x: -x["nulls"])
    report["null_profile"] = null_profile

    # --- 3. Flag distributions ---
    flag_cols = [
        c
        for c in (
            "eto_source",
            "clima_source",
            "pib_source",
            "sinan_status",
            "is_transition_week",
        )
        if c in cols
    ]
    flags = {}
    for fc in flag_cols:
        rows = con.execute(
            f"""
            SELECT CAST({fc} AS VARCHAR) AS v, count(*)::BIGINT AS n
            FROM read_parquet('{src}')
            GROUP BY 1
            ORDER BY n DESC
            """
        ).fetchall()
        flags[fc] = [{"value": r[0], "n": int(r[1])} for r in rows]
    report["flag_distributions"] = flags

    # --- 4. Expected lacuna tests ---
    expected_tests = []

    # ETo nulls
    eto_nulls = next(x["nulls"] for x in null_profile if x["column"] == "eto_sum")
    expected_tests.append(classify_count(eto_nulls, DOC_ETO_NULL_CELLS, "eto_sum null cells (~00 §6.1)"))

    eto_by_src = con.execute(
        f"""
        SELECT CAST(eto_source AS VARCHAR) AS src,
               sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END)::BIGINT AS eto_nulls,
               count(*)::BIGINT AS n
        FROM read_parquet('{src}')
        GROUP BY 1
        ORDER BY eto_nulls DESC
        """
    ).fetchall()
    report["eto_nulls_by_eto_source"] = [
        {"eto_source": r[0], "eto_nulls": int(r[1]), "n": int(r[2])} for r in eto_by_src
    ]

    # specific missing flags
    for src_name, exp in (
        ("missing_2024_2025", 5_571),
        ("missing_brdwgd_gap", 5_571),
    ):
        obs = next((r[1] for r in eto_by_src if r[0] == src_name), 0)
        # for these sources, cells with that source are the "gap" markers
        n_src = next((r[2] for r in eto_by_src if r[0] == src_name), 0)
        expected_tests.append(classify_count(int(n_src), exp, f"eto_source={src_name} rows"))

    brdwgd_orig_eto_null = next(
        (int(r[1]) for r in eto_by_src if r[0] == "brdwgd_original"), 0
    )
    expected_tests.append(
        classify_count(brdwgd_orig_eto_null, 47_205, "eto_sum null where eto_source=brdwgd_original")
    )

    # PIB
    pib_nulls = next(x["nulls"] for x in null_profile if x["column"] == "pib_mil_reais")
    expected_tests.append(classify_count(pib_nulls, DOC_PIB_NULL_CELLS, "pib_mil_reais null cells (~00 §6.2)"))

    pib_by_year = con.execute(
        f"""
        SELECT ano_epi,
               sum(CASE WHEN pib_mil_reais IS NULL THEN 1 ELSE 0 END)::BIGINT AS pib_nulls,
               count(*)::BIGINT AS n
        FROM read_parquet('{src}')
        GROUP BY 1
        ORDER BY 1
        """
    ).fetchall()
    report["pib_nulls_by_ano_epi"] = [
        {"ano_epi": int(r[0]), "pib_nulls": int(r[1]), "n": int(r[2])} for r in pib_by_year
    ]
    for y, exp in ((2000, 295_263), (2001, 295_263), (2024, 292_478), (2025, 292_477)):
        # doc gives pairs 590526 for 2000-2001 and 584955 for 2024-2025; per-year ~ half
        obs = next((int(r[1]) for r in pib_by_year if int(r[0]) == y), 0)
        # loose: just check high null rate in those years
        n_y = next((int(r[2]) for r in pib_by_year if int(r[0]) == y), 1)
        pct = 100.0 * obs / n_y
        expected_tests.append(
            {
                "test": f"pib null share ano_epi={y}",
                "observed_nulls": obs,
                "observed_pct": round(pct, 2),
                "expected": "near 100% for 2000/2001/2024/2025",
                "status": "confirmed" if pct >= 95.0 else "mismatch",
            }
        )

    # Guamare negative PIB (not null — documented anomaly)
    guamare = con.execute(
        f"""
        SELECT count(*)::BIGINT
        FROM read_parquet('{src}')
        WHERE cod_mun = '2404507' AND ano_epi = 2012 AND pib_mil_reais < 0
        """
    ).fetchone()[0]
    expected_tests.append(
        {
            "test": "Guamare/RN 2012 pib_mil_reais < 0",
            "observed": int(guamare),
            "expected": 52,
            "status": "confirmed" if abs(int(guamare) - 52) <= 5 else ("confirmed" if guamare > 0 else "mismatch"),
        }
    )

    # IDHM / Gini
    idhm_nulls = next(x["nulls"] for x in null_profile if x["column"] == "idhm")
    gini_nulls = next(x["nulls"] for x in null_profile if x["column"] == "gini")
    expected_tests.append(classify_count(idhm_nulls, DOC_IDHM_NULL_CELLS, "idhm null cells (~00 §6.3)"))
    expected_tests.append(
        {
            "test": "gini null cells (approx same order as idhm)",
            "observed": gini_nulls,
            "expected_approx": DOC_IDHM_NULL_CELLS,
            "status": "confirmed"
            if abs(gini_nulls - idhm_nulls) <= max(1000, int(0.2 * max(idhm_nulls, 1)))
            else "mismatch",
        }
    )

    # Transition weeks
    for ano, sem in ((1999, 52), (2026, 1)):
        n = con.execute(
            f"""
            SELECT count(*)::BIGINT FROM read_parquet('{src}')
            WHERE ano_epi = {ano} AND sem_epi = {sem}
            """
        ).fetchone()[0]
        expected_tests.append(
            {
                "test": f"transition week {ano}-W{sem:02d} present",
                "observed_rows": int(n),
                "expected": EXPECTED_NMUN,
                "status": "confirmed" if int(n) == EXPECTED_NMUN else "mismatch",
            }
        )

    report["expected_lacuna_tests"] = expected_tests

    # --- 5. Unexpected holes ---
    unexpected = []

    # unknown eto_source
    n_unknown = next(
        (x["n"] for x in flags.get("eto_source", []) if x["value"] == "unknown"), 0
    )
    unexpected.append(
        {
            "check": "eto_source=unknown",
            "n": n_unknown,
            "status": "ok" if n_unknown == 0 else "unexpected",
            "note": "historical BUG-F2; should be 0 on live base",
        }
    )

    pop_nulls = next(x["nulls"] for x in null_profile if x["column"] == "populacao_total")
    unexpected.append(
        {
            "check": "populacao_total nulls",
            "n": pop_nulls,
            "null_pct": round(100.0 * pop_nulls / nrows, 4),
            "status": "ok" if pop_nulls / nrows < 0.01 else "unexpected",
            "note": "doc suggests ~100% coverage; tiny transition-week NaNs may be ok",
        }
    )

    climate_core = [c for c in ("tmax_mean", "tmin_mean", "pr_sum", "rh_mean", "rs_mean") if c in cols]
    climate_by_year = {}
    for c in climate_core:
        rows = con.execute(
            f"""
            SELECT ano_epi,
                   100.0 * sum(CASE WHEN {c} IS NULL THEN 1 ELSE 0 END) / count(*) AS null_pct
            FROM read_parquet('{src}')
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchall()
        climate_by_year[c] = [{"ano_epi": int(r[0]), "null_pct": round(float(r[1]), 4)} for r in rows]
        spikes = [x for x in climate_by_year[c] if x["null_pct"] > 5.0 and x["ano_epi"] not in (1999, 2026)]
        if spikes:
            unexpected.append(
                {
                    "check": f"{c} null_pct > 5% by year (excl transition years)",
                    "spikes": spikes[:15],
                    "status": "unexpected",
                }
            )
        else:
            unexpected.append(
                {
                    "check": f"{c} yearly null_pct",
                    "status": "ok",
                    "note": "no year >5% null outside 1999/2026",
                }
            )
    report["climate_null_pct_by_ano_epi"] = climate_by_year

    if "regiao_sigla" in cols:
        climate_by_reg = {}
        for c in climate_core:
            rows = con.execute(
                f"""
                SELECT CAST(regiao_sigla AS VARCHAR) AS reg,
                       100.0 * sum(CASE WHEN {c} IS NULL THEN 1 ELSE 0 END) / count(*) AS null_pct,
                       count(*)::BIGINT AS n
                FROM read_parquet('{src}')
                GROUP BY 1
                ORDER BY null_pct DESC
                """
            ).fetchall()
            climate_by_reg[c] = [
                {"regiao": r[0], "null_pct": round(float(r[1]), 4), "n": int(r[2])} for r in rows
            ]
            high = [x for x in climate_by_reg[c] if x["null_pct"] > 2.0]
            unexpected.append(
                {
                    "check": f"{c} by regiao_sigla",
                    "status": "unexpected" if high else "ok",
                    "detail": climate_by_reg[c],
                }
            )
        report["climate_null_pct_by_regiao"] = climate_by_reg

    # high null columns that are NOT the known gap vars
    known_gap_cols = {
        "eto_sum",
        "pib_mil_reais",
        "pib_per_capita",
        "idhm",
        "gini",
        "incidencia_100k",
        "pib_source",
        "tmed_mean",
        "tmax_mean",
        "tmin_mean",
        "pr_sum",
        "rh_mean",
        "rs_mean",
        "populacao_total",
        "densidade_hab_km2",
    }
    # lags inherit climate/ETo edge gaps; pib* inherit PIB gaps
    for x in null_profile:
        col = x["column"]
        if col.startswith("eto_sum_lag") or col.endswith(
            ("_lag1", "_lag2", "_lag3", "_lag4")
        ):
            known_gap_cols.add(col)
        if col.startswith("pib"):
            known_gap_cols.add(col)

    high_other = [
        x
        for x in null_profile
        if x["null_pct"] > 1.0 and x["column"] not in known_gap_cols
    ]
    unexpected.append(
        {
            "check": "columns with >1% null outside known gap set",
            "status": "unexpected" if high_other else "ok",
            "columns": high_other[:30],
        }
    )
    report["unexpected"] = unexpected

    # --- Summary verdict ---
    integ_ok = all(
        integrity[k]["ok"]
        for k in ("ncols", "nrows", "n_municipios", "unique_keys", "sum_casos_confirmados")
    )
    expected_mismatch = [t for t in expected_tests if t.get("status") == "mismatch"]
    unexpected_hits = [u for u in unexpected if u.get("status") == "unexpected"]
    report["verdict"] = {
        "integrity_ok": integ_ok,
        "expected_tests_mismatch": len(expected_mismatch),
        "unexpected_findings": len(unexpected_hits),
        "overall": "PASS"
        if integ_ok and not expected_mismatch and not unexpected_hits
        else ("PASS_WITH_NOTES" if integ_ok and not unexpected_hits else "NEEDS_REVIEW"),
    }

    md = render_md(report)
    print(md)
    if args.md:
        args.md.write_text(md, encoding="utf-8")
        print(f"\nWrote {args.md}", file=sys.stderr)
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Wrote {args.json}", file=sys.stderr)
    return 0


def render_md(report: dict) -> str:
    lines: list[str] = []
    v = report["verdict"]
    lines.append("# Auditoria de lacunas — principal (auto)")
    lines.append("")
    lines.append(f"**Arquivo**: `{report['principal']}`")
    lines.append(f"**Método**: {report['method']}")
    lines.append(f"**Verdict**: **{v['overall']}**")
    lines.append("")
    lines.append("## 1. Integridade")
    lines.append("")
    lines.append("| Check | Observed | Expected | OK |")
    lines.append("|---|---:|---:|:---:|")
    integ = report["integrity"]
    for key, label in (
        ("ncols", "ncols"),
        ("nrows", "nrows"),
        ("n_municipios", "municipios"),
        ("sum_casos_confirmados", "SUM(casos_confirmados)"),
    ):
        o = integ[key]
        lines.append(
            f"| {label} | {o['observed']:,} | {o['expected']:,} | {'yes' if o['ok'] else 'NO'} |"
        )
    uk = integ["unique_keys"]
    lines.append(
        f"| unique (cod_mun, ano_epi, sem_epi) | {uk['observed']:,} | =nrows {uk['nrows']:,} | "
        f"{'yes' if uk['ok'] else 'NO'} |"
    )
    lines.append("")
    lines.append("## 2. Null profile (top 25 by null count)")
    lines.append("")
    lines.append("| Column | Nulls | Null % |")
    lines.append("|---|---:|---:|")
    for x in report["null_profile"][:25]:
        lines.append(f"| `{x['column']}` | {x['nulls']:,} | {x['null_pct']} |")
    lines.append("")
    lines.append("## 3. Flag distributions")
    lines.append("")
    for fc, rows in report["flag_distributions"].items():
        lines.append(f"### `{fc}`")
        lines.append("")
        lines.append("| Value | N |")
        lines.append("|---|---:|")
        for r in rows:
            lines.append(f"| `{r['value']}` | {r['n']:,} |")
        lines.append("")
    lines.append("## 4. Expected lacuna tests (doc 00 §6)")
    lines.append("")
    lines.append("| Test | Status | Detail |")
    lines.append("|---|---|---|")
    for t in report["expected_lacuna_tests"]:
        detail = {k: t[k] for k in t if k not in ("test", "status")}
        lines.append(f"| {t['test']} | **{t['status']}** | `{detail}` |")
    lines.append("")
    lines.append("### ETo nulls by `eto_source`")
    lines.append("")
    lines.append("| eto_source | eto_nulls | n |")
    lines.append("|---|---:|---:|")
    for r in report["eto_nulls_by_eto_source"]:
        lines.append(f"| `{r['eto_source']}` | {r['eto_nulls']:,} | {r['n']:,} |")
    lines.append("")
    lines.append("## 5. Unexpected / exploratory")
    lines.append("")
    for u in report["unexpected"]:
        lines.append(f"- **{u['check']}**: status=`{u['status']}` — `{ {k:u[k] for k in u if k not in ('check','status')} }`")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
