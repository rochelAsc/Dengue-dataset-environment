# Zenodo deposit plan (DSW public-availability)

DSW requires a **public download URL at submission** (Zenodo / Figshare / OSF / GitHub). Bulk `*.parquet` stay out of git; deposit them here.

## Package contents (proposed)

| Artifact | Path in repo (local) | Notes |
|---|---|---|
| Principal panel | `data/processed/base_analitica_dengue_2000_2025.parquet` | Required |
| Backup v1/v2/v3 | `data/processed/*_v*_backup.parquet` | Optional but useful |
| Data dictionary | export from `docs/project/04 - DICIONÁRIO DE DADOS.md` (PDF/MD) | Required |
| Column checklist / schema JSON | generate at deposit time (`ncols=80`) | Recommended |
| Checksums | `SHA256SUMS.txt` for all deposited binaries | Required |
| Imputation map | `data/external/mapa_imputacao_pr.csv` | If present |
| License | CC-BY-4.0 (or project choice) | Required |
| README_ZENODO.md | short reuse guide + cite | Required |

**Do not deposit** raw SINAN microdata redistributions if DATASUS license forbids; prefer the **aggregated** principal panel + code to rebuild from official FTP.

## Metadata (draft)

- **Title:** Dengue Brasil 2000–2025: municipality × CDC-week analytical panel  
- **Creators:** (fill)  
- **Keywords:** dengue, SINAN, BR-DWGD, panel data, Brazil, epidemiological week, data engineering  
- **Related identifiers:** this GitHub repo; future DSW DOI  

## GitHub cite block (README)

After deposit, replace the placeholder in root `README.md`:

```markdown
## Cite

Dataset: <AUTHORS> (<YEAR>). Dengue Brasil 2000–2025 analytical panel. Zenodo. https://doi.org/10.5281/zenodo.XXXXXXX
Code: https://github.com/<org>/Dengue-dataset-environment
```

## Pre-upload checklist

1. Re-run `python src/dengue_panel/audit/confirmacao_readonly.py`  
2. Re-run `python src/dengue_panel/audit/auditar_lacunas_principal.py`  
3. Confirm invariants: 80 / 7_604_415 / 21_587_091  
4. Write `SHA256SUMS.txt`  
5. Upload; paste DOI into `OUTLINE.md` + README  
