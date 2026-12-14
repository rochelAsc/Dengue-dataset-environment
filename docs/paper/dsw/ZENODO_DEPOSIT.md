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
- **Related identifiers:** this GitHub repo; future paper DOI  
- **Published DOI:** https://doi.org/10.5281/zenodo.25153215  
- **Concept DOI:** https://doi.org/10.5281/zenodo.25153214  
- **Record:** https://zenodo.org/records/25153215  

## GitHub cite block (README)

```markdown
## Cite

Dataset: Andrey, R. (2026). Dengue Brasil 2000–2025: municipality × CDC-week analytical panel. Zenodo. https://doi.org/10.5281/zenodo.25153215
Code: https://github.com/rochelAsc/Dengue-dataset-environment
```

## Pre-upload checklist

1. [x] Re-run `python src/dengue_panel/audit/confirmacao_readonly.py` (2026-12-13: 80 / 7,604,415 / 21,587,091)  
2. [x] Re-run `python src/dengue_panel/audit/auditar_lacunas_principal.py` → **PASS** (`docs/paper/dsw/deposit/AUDIT_LACUNAS.md`)  
3. [x] Confirm invariants: 80 / 7_604_415 / 21_587_091  
4. [x] Write `SHA256SUMS.txt` (+ package under `deposit/zenodo_package/`)  
5. [x] Upload + publish deposition **25153215**; DOI pasted into `OUTLINE.md` + README (2026-12-13)  

**Note:** orphan incomplete draft **25160706** (failed mid-upload) — discard in Zenodo UI if still present. Revoke any token that appeared in chat/terminal.

### Upload / republish helpers

```bash
# token: https://zenodo.org/account/settings/applications/  (deposit:write + deposit:actions)
set ZENODO_TOKEN=...
python deposit/upload_zenodo.py                                    # reuses saved draft id if present
python deposit/upload_zenodo.py --deposition-id 25153215 --publish-only
```

