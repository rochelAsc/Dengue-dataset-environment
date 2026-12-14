# Layout note (2026-12-07 overhaul)

Project docs (`00`–`09`) previously lived under `Artigos Dengue/docs/`. Code/data lived under `Datasets do Artigo Dengue/`.

**Current locations**

| Old | New |
|---|---|
| `Artigos Dengue/docs/*` | `docs/project/*` |
| `Artigos Dengue/historico/*` | `docs/archive/*` (local-only; gitignored) |
| `Datasets do Artigo Dengue/*.py` (root phases/audit) | `src/dengue_panel/{assemble,audit}/` |
| `Datasets do Artigo Dengue/DATASET DENGUE/` | `data/raw/dengue/` (+ scripts in `src/dengue_panel/dengue/`) |
| `Datasets do Artigo Dengue/DATASET CLIMA/` | `data/raw/climate/` |
| `Datasets do Artigo Dengue/DATASET POPULAÇÃO/` | `data/raw/population/` |
| `Datasets do Artigo Dengue/DATASET SOCIOAMBIENTAL/` | `data/raw/socio/` |
| Principal / backups | `data/processed/` |
| Weekly intermediates | `data/interim/` |
| `_superseded/` | repo-root `_superseded/` |

Single path helper: `src/dengue_panel/paths.py` (`DATA_DIR`, `PRINCIPAL`, `RAW_*`).

Internal wiki-links among `00`–`09` still use document titles; path mentions of the old folders inside those files are historical until a docs backtrack pass.
