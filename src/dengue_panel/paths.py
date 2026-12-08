"""Single source of truth for repo and data locations."""
from __future__ import annotations

from pathlib import Path

# src/dengue_panel/paths.py -> repo root is parents[2]
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

RAW_DIR = DATA_DIR / "raw"
RAW_DENGUE = RAW_DIR / "dengue"
RAW_CLIMATE = RAW_DIR / "climate"
RAW_POPULATION = RAW_DIR / "population"
RAW_SOCIO = RAW_DIR / "socio"

INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
EXTERNAL_DIR = DATA_DIR / "external"

SUPERSEDED_DIR = REPO_ROOT / "_superseded"
DOCS_DIR = REPO_ROOT / "docs"
DOCS_PROJECT = DOCS_DIR / "project"
DOCS_PAPER_DSW = DOCS_DIR / "paper" / "dsw"
DOCS_ARCHIVE = DOCS_DIR / "archive"
ANALYSIS_DIR = REPO_ROOT / "analysis"

PRINCIPAL = PROCESSED_DIR / "base_analitica_dengue_2000_2025.parquet"
PRINCIPAL_V1_BACKUP = PROCESSED_DIR / "base_analitica_dengue_2000_2025_v1_backup.parquet"
PRINCIPAL_V2_BACKUP = PROCESSED_DIR / "base_analitica_dengue_2000_2025_v2_backup.parquet"
PRINCIPAL_V3_BACKUP = PROCESSED_DIR / "base_analitica_dengue_2000_2025_v3_backup.parquet"

# Legacy name aliases used while patching scripts (same Path objects).
DATASET_DENGUE = RAW_DENGUE
DATASET_CLIMA = RAW_CLIMATE
DATASET_POPULACAO = RAW_POPULATION
DATASET_SOCIOAMBIENTAL = RAW_SOCIO
# Keep BASE_DIR == DATA_DIR for scripts that join domain folders under the data root.
BASE_DIR = DATA_DIR
