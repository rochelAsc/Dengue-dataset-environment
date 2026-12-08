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
Metadata-only confirmation of intermediate Parquet/CSV artifacts.

Uses PyArrow Parquet *footer* metadata (schema + num_rows). Does NOT scan
row payloads or run aggregations. CSV: header line only.

Usage (CWD or any):
  python confirmar_artefatos_meta.py
  python confirmar_artefatos_meta.py --json
"""
import argparse
import json
import sys
import pyarrow.parquet as pq

# Paths relative to data root. Order follows docs checklist.
CHECKLIST: list[tuple[str, str]] = [
    ("interim/sinan_semanal_agregado.parquet", "SINAN weekly aggregate"),
    ("interim/brdwgd_semanal_2020_2024.parquet", "BR-DWGD Zenodo weekly merge output"),
    ("processed/base_analitica_dengue_2000_2025.parquet", "Principal analytic base"),
    ("processed/base_analitica_dengue_2000_2025_v1_backup.parquet", "Backup v1"),
    ("processed/base_analitica_dengue_2000_2025_v2_backup.parquet", "Backup v2"),
    ("processed/base_analitica_dengue_2000_2025_v3_backup.parquet", "Backup v3"),
    ("pib_2022_2023.parquet", "PIB 2022-23 at data ROOT (expected MISSING)"),
    ("raw/socio/pib_2022_2023.parquet", "PIB 2022-23 (live)"),
    ("raw/socio/pib_municipal_anual.parquet", "PIB SIDRA"),
    ("raw/socio/idhm_municipal.parquet", "IDHM"),
    ("raw/socio/gini_municipal.parquet", "Gini"),
    ("raw/socio/densidade_demografica.parquet", "Densidade"),
    ("raw/socio/municipio_uf_regiao.parquet", "UF/região"),
    ("raw/population/dados_populacao_parquet/pop_mun_ano.parquet", "Pop mun×ano"),
    ("raw/population/dados_populacao_parquet/pop_mun_ano_sexo.parquet", "Pop mun×ano×sexo"),
    ("raw/population/dados_populacao_parquet/pop_mun_ano_faixa.parquet", "Pop mun×ano×faixa"),
    ("raw/population/dados_populacao_parquet/pop_brasil_2000_2025.parquet", "Pop Brasil"),
    ("raw/climate/parquets/dados_clima_brdwgd_diario.parquet", "Clima BR-DWGD diário"),
    ("raw/climate/parquets/dados_clima_nasa_diario.parquet", "Clima NASA diário"),
    ("raw/climate/parquets/dados_clima_nasa_retry.parquet", "Clima NASA retry"),
    ("raw/climate/parquets/dados_clima_diario_unificado.parquet", "Clima diário unificado"),
    ("raw/climate/parquets/dados_clima_semanal.parquet", "Clima semanal"),
    ("raw/climate/parquets/municipios_coords.csv", "Coords CSV (header only)"),
    ("raw/climate/brdwgd_zenodo/Tmax_3.2.3.parquet", "Zenodo Tmax"),
    ("raw/climate/brdwgd_zenodo/Tmin_3.2.3.parquet", "Zenodo Tmin"),
    ("raw/climate/brdwgd_zenodo/pr_3.2.3.parquet", "Zenodo pr"),
    ("raw/climate/brdwgd_zenodo/RH_3.2.3.parquet", "Zenodo RH"),
    ("raw/climate/brdwgd_zenodo/Rs_3.2.3.parquet", "Zenodo Rs"),
    ("raw/climate/brdwgd_zenodo/ETo_3.2.3.parquet", "Zenodo ETo"),
]


def meta_parquet(path: Path) -> dict:
    pf = pq.ParquetFile(path)
    schema = pf.schema_arrow
    names = list(schema.names)
    types = [str(schema.field(i).type) for i in range(len(names))]
    return {
        "status": "present",
        "kind": "parquet",
        "size_bytes": path.stat().st_size,
        "ncols": len(names),
        "nrows": pf.metadata.num_rows if pf.metadata is not None else None,
        "n_row_groups": pf.metadata.num_row_groups if pf.metadata is not None else None,
        "columns": names,
        "dtypes": types,
    }


def meta_csv_header(path: Path) -> dict:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        header = f.readline().strip()
    cols = [c.strip() for c in header.split(",")] if header else []
    return {
        "status": "present",
        "kind": "csv_header",
        "size_bytes": path.stat().st_size,
        "ncols": len(cols),
        "nrows": None,
        "n_row_groups": None,
        "columns": cols,
        "dtypes": [],
    }


def inspect(rel: str, note: str) -> dict:
    path = BASE_DIR.joinpath(*Path(rel).parts)
    row = {"path": rel.replace("\\", "/"), "note": note}
    if not path.exists():
        row.update(
            {
                "status": "MISSING",
                "kind": None,
                "size_bytes": None,
                "ncols": None,
                "nrows": None,
                "n_row_groups": None,
                "columns": [],
                "dtypes": [],
            }
        )
        return row
    try:
        if path.suffix.lower() == ".csv":
            row.update(meta_csv_header(path))
        else:
            row.update(meta_parquet(path))
    except Exception as exc:  # noqa: BLE001 — report and continue
        row.update(
            {
                "status": f"ERROR: {exc}",
                "kind": path.suffix,
                "size_bytes": path.stat().st_size if path.exists() else None,
                "ncols": None,
                "nrows": None,
                "n_row_groups": None,
                "columns": [],
                "dtypes": [],
            }
        )
    return row


def fmt_size(n: int | None) -> str:
    if n is None:
        return "—"
    if n >= 1024**3:
        return f"{n / 1024**3:.2f} GB"
    if n >= 1024**2:
        return f"{n / 1024**2:.1f} MB"
    if n >= 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n} B"


def print_markdown(rows: list[dict]) -> None:
    print("| Path | Status | Size | ncols | nrows | Note |")
    print("|---|---|---:|---:|---:|---|")
    for r in rows:
        ncols = r["ncols"] if r["ncols"] is not None else "—"
        nrows = f"{r['nrows']:,}" if isinstance(r["nrows"], int) else "—"
        print(
            f"| `{r['path']}` | {r['status']} | {fmt_size(r['size_bytes'])} "
            f"| {ncols} | {nrows} | {r['note']} |"
        )
    print()
    for r in rows:
        if r["status"] != "present" or not r["columns"]:
            continue
        cols = ", ".join(f"`{c}`" for c in r["columns"][:40])
        more = "" if len(r["columns"]) <= 40 else f" … (+{len(r['columns']) - 40})"
        print(f"- **{r['path']}** ({r['ncols']} cols): {cols}{more}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true", help="Emit JSON instead of markdown")
    args = ap.parse_args()
    rows = [inspect(rel, note) for rel, note in CHECKLIST]
    if args.json:
        json.dump(rows, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        print(f"BASE_DIR = `{BASE_DIR}`")
        print(f"Method = PyArrow ParquetFile footer / CSV header line only\n")
        print_markdown(rows)
        missing = [r["path"] for r in rows if r["status"] == "MISSING"]
        print(f"\nMISSING count: {len(missing)}")
        for m in missing:
            print(f"  - {m}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
