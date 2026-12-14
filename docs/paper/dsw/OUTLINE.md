# SBBD DSW — manuscript outline

**Working title (PT):** Painel município–semana epidemiológica de dengue, clima e covariáveis socioambientais para o Brasil (2000–2025)

**Venue:** [SBBD Dataset Showcase Workshop (DSW)](https://sbbd.org.br/2026/dsw-en/) (outline retained; primary CS target now **JIDM** — see [`ZENODO_DEPOSIT.md`](ZENODO_DEPOSIT.md))  
**Format:** SBC template, 6–10 pages + ≤2 for ack/refs; PT/EN/ES + English abstract  
**Contribution type:** curated multi-source analytical panel (data engineering / e-Science), not a modeling paper  
**Dataset DOI:** https://doi.org/10.5281/zenodo.25174434 (concept: https://doi.org/10.5281/zenodo.25153214)  
**Record:** https://zenodo.org/records/25174434

## Abstract framing (EN, draft)

We release a municipality × CDC epidemiological-week panel for Brazil (2000–2025) that integrates dengue notifications (SINAN), population (POPSVS), climate (BR-DWGD + NASA POWER), and socioenvironmental covariates (PIB, IDHM, Gini, density). The dataset comprises 7,604,415 rows and 80 columns (5,571 municipalities × 1,365 weeks) with provenance flags, documented lacunas, and reproducible quality checks for reuse in data science and epidemiological modeling.

## Section map (DSW checklist → project docs)

| DSW block | Draft from | Paper section |
|---|---|---|
| Sources + methodology | `docs/project/01`, `02` | 2 Methods (pipeline figure) |
| Schema / dictionary | `docs/project/04` | 3 Data model |
| Quantitative + missingness | `docs/project/00`, `09` | 4 Dataset characterization |
| Novelty / curation value | `docs/project/06…/02XX` | 2.x Harmonization challenges |
| Limitations + reuse ideas | `docs/project/02` §7 | 5 Usage notes & RQs |
| Public URL | Zenodo https://doi.org/10.5281/zenodo.25174434 | Availability |
| Technical validation figures | `docs/project/00` §7.2 | 4.x Validation (sanity only) |
| Use of AI (mandatory) | — | Unnumbered before References |

## Figures to produce (`analysis/`)

1. National confirmed-cases series 2000–2025 (highlight 2024)
2. Seasonality by region (5 curves)
3. Incidence heatmap UF × year
4. Municipal incidence map (e.g. 2024)
5. Lag correlation heatmap (`pr_sum_lag*` vs cases; national sanity)

## Explicit non-goals (Paper 1)

- Poisson/NegBin FE or causal attribution
- Splicing SIDRA tabela 21 PIB for 2000–2001 into série 5938
- BR-DWGD v3.2.4 Gate C rebuild

## Writing order

1. [x] Freeze Zenodo package + checksums + publish DOI (`10.5281/zenodo.25174434`, v2 with fixed sidecars)  
2. Data Records tables from fingerprint + doc 09  
3. Methods compress from doc 01 (CS voice: integration/provenance)  
4. Validation + figures  
5. Limitations / reuse  
6. AI-use subsection + English abstract polish  
