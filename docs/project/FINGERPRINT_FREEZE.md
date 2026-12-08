# Fingerprint freeze (repo overhaul)

- Date: 2026-12-07
- Pre-move file: `Datasets do Artigo Dengue/base_analitica_dengue_2000_2025.parquet`
- Post-move file: `data/processed/base_analitica_dengue_2000_2025.parquet`
- Post-move smoke (`confirmacao_readonly.py`): **80 / 7,604,415 / 21,587,091** — unchanged

## Invariants (must hold after restructure)

| Metric | Value |
|---|---|
| ncols | **80** |
| nrows | **7_604_415** |
| sum(casos_confirmados) | **21_587_091** |
| Documented col_hash (doc 00/07) | `07d18892062babf9` |
| Measured sha256 of `','.join(colnames)` [:16] | `55a8dc2c811c6a48` |

Row/column/case counts match docs 00/09. Documented `col_hash` may use a different recipe than bare column-name join; **do not mutate** the principal parquet. Post-move smoke re-checks nrows/casos/ncols only unless the original hash recipe is recovered.

Do not mutate the principal parquet during restructure.
