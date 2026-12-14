# Dengue Brasil 2000–2025: municipality × CDC-week analytical panel

Curated panel for Brazil dengue research and data science reuse.

## Contents

| File | Description |
|---|---|
| `base_analitica_dengue_2000_2025.parquet` | Principal panel (required) |
| `base_analitica_dengue_2000_2025_v*_backup.parquet` | Version backups (optional lineage) |
| `schema_80cols.json` | Column names + Parquet types (`ncols=80`) |
| `DICIONARIO_DE_DADOS.md` | Full data dictionary |
| `mapa_imputacao_pr.csv` | Precipitation imputation map |
| `AUDIT_LACUNAS.md` / `.json` | Pre-deposit integrity + lacuna audit |
| `SHA256SUMS.txt` | SHA-256 checksums for all deposited binaries/sidecars |
| `LICENSE.txt` | CC BY 4.0 |

## Invariants (frozen)

| Metric | Value |
|---|---|
| ncols | 80 |
| nrows | 7,604,415 |
| municipalities | 5,571 |
| SUM(casos_confirmados) | 21,587,091 |
| Grain | municipality (`cod_mun`) × CDC epi-week (`ano_epi`, `sem_epi`) |

Pre-upload audit verdict: **PASS** (see `AUDIT_LACUNAS.md`).

## What this is / is not

- **Is:** aggregated municipality–week panel integrating SINAN notifications, POPSVS population, BR-DWGD + NASA POWER climate, and socioenvironmental covariates (PIB, IDHM, Gini, density), with provenance flags and documented lacunas.
- **Is not:** raw SINAN microdata. Rebuild inputs from official DATASUS/IBGE/FTP sources using the companion code repository.

## Code

https://github.com/rochelAsc/Dengue-dataset-environment

Reproduce checks:

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python src/dengue_panel/audit/confirmacao_readonly.py
python src/dengue_panel/audit/auditar_lacunas_principal.py
```

## License

Creative Commons Attribution 4.0 International (CC BY 4.0).

## Cite

Andrey, R. (2026). Dengue Brasil 2000–2025: municipality × CDC-week analytical panel. Zenodo. https://doi.org/10.5281/zenodo.25174434 (concept: https://doi.org/10.5281/zenodo.25153214)

Code: https://github.com/rochelAsc/Dengue-dataset-environment
