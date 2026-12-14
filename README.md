# Dengue-dataset-environment

Municipality × CDC epidemiological-week analytical panel for **Brazil dengue 2000–2025** (SINAN + climate + population + socioenvironmental covariates).

Target venue for the dataset paper: **SBBD Dataset Showcase Workshop (DSW)** — see [`docs/paper/dsw/OUTLINE.md`](docs/paper/dsw/OUTLINE.md).

## Layout

| Path | Content |
|---|---|
| `src/dengue_panel/` | Pipeline package (`dengue`, `climate`, `population`, `socio`, `assemble`, `audit`) |
| `data/raw/` | Domain inputs (`dengue`, `climate`, `population`, `socio`) |
| `data/interim/` | Intermediate weekly / phase outputs |
| `data/processed/` | Principal parquet + version backups |
| `data/external/` | Reference artifacts (e.g. imputation map) |
| `docs/project/` | Living docs `00`–`09` |
| `docs/paper/dsw/` | DSW outline + Zenodo deposit list |
| `docs/archive/` | Legacy HANDOFFs |
| `analysis/` | Figure scripts for DSW validation |
| `_superseded/` | Quarantined scripts (**do not run**) |

`*.csv` / `*.parquet` stay gitignored; publish bulk data via Zenodo (see [`docs/paper/dsw/ZENODO_DEPOSIT.md`](docs/paper/dsw/ZENODO_DEPOSIT.md)).

## Setup

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
```

Or run scripts with `PYTHONPATH=src`:

```bash
python src/dengue_panel/audit/confirmacao_readonly.py
python src/dengue_panel/audit/auditar_lacunas_principal.py
python src/dengue_panel/audit/confirmar_artefatos_meta.py
```

## Invariants (do not mutate casually)

| Metric | Value |
|---|---|
| ncols | 80 |
| nrows | 7_604_415 |
| sum(casos_confirmados) | 21_587_091 |
| Principal | `data/processed/base_analitica_dengue_2000_2025.parquet` |

See [`docs/project/FINGERPRINT_FREEZE.md`](docs/project/FINGERPRINT_FREEZE.md).

## Cite

Dataset: Andrey, R. (2026). Dengue Brasil 2000–2025: municipality × CDC-week analytical panel. Zenodo. https://doi.org/10.5281/zenodo.25174434 (concept: https://doi.org/10.5281/zenodo.25153214)  

Code: https://github.com/rochelAsc/Dengue-dataset-environment
