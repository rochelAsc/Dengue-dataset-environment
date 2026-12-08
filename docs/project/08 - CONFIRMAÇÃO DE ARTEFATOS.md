**Projeto**: Dengue Brasil 2000-2025  
**Versão deste documento**: 1.0  
**Data**: 07 de dezembro de 2026  
**Status**: vivo  
**Método**: **metadata-only** — PyArrow `ParquetFile` footer (schema + `num_rows`); CSV = primeira linha (header). Sem scan de payloads, sem `SUM`/`GROUP BY`.  
**Script**: `Datasets do Artigo Dengue/confirmar_artefatos_meta.py`

**Cruzamentos**: [[00 - ESTADO ATUAL DO DATASET]] · [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] · [[03 - REPRODUTIBILIDADE]] · [[09 - AUDITORIA DE LACUNAS]]

---

## 1. Quarentena SUPERSEDED

Sete scripts **não canônicos** foram movidos para `Datasets do Artigo Dengue/_superseded/` (não deletados). Ver `_superseded/README.md`.

| Quarantined | CANON successor |
|---|---|
| `_superseded/agregar_clima_semanal.py` | `DATASET CLIMA/agregar_clima_semanal_v2.py` |
| `_superseded/corrigir_pr_faltante.py` | `DATASET CLIMA/corrigir_pr_faltante_v3_geografico.py` |
| `_superseded/corrigir_pr_faltante_v2.py` | `DATASET CLIMA/corrigir_pr_faltante_v3_geografico.py` |
| `_superseded/testar_unidades.R` | `DATASET CLIMA/testar_unidades_v2.R` |
| `_superseded/interpolar_atlas.py` | interpolação em `merge_final.py` |
| `_superseded/diagnosticar_e_corrigir_sinan.py` | `reconstruir_sinan_v3.py` |
| `_superseded/reconstruir_sinan_correto.py` | `reconstruir_sinan_v3.py` |

---

## 2. Resultado da confirmação (07/12/2026)

`BASE_DIR` = `Datasets do Artigo Dengue/`.

| Path | Status | Size | ncols | nrows | Note |
|---|---|---:|---:|---:|---|
| `sinan_semanal_agregado.parquet` | present | 11.7 MB | 24 | 1,323,461 | SINAN weekly aggregate |
| `brdwgd_semanal_2020_2024.parquet` | present | 44.7 MB | 13 | 1,051,785 | BR-DWGD Zenodo weekly |
| `base_analitica_dengue_2000_2025.parquet` | present | 1.36 GB | 80 | 7,604,415 | Principal |
| `base_analitica_dengue_2000_2025_v1_backup.parquet` | present | 1.33 GB | 75 | 7,604,415 | Backup v1 |
| `base_analitica_dengue_2000_2025_v2_backup.parquet` | present | 1.34 GB | 79 | 7,604,415 | Backup v2 |
| `base_analitica_dengue_2000_2025_v3_backup.parquet` | present | 1.34 GB | 80 | 7,604,415 | Backup v3 |
| `pib_2022_2023.parquet` (raiz) | **MISSING** | — | — | — | Esperado — ver §3 |
| `DATASET SOCIOAMBIENTAL/pib_2022_2023.parquet` | present | 141.0 KB | 3 | 11,140 | PIB 2022-23 live |
| `DATASET SOCIOAMBIENTAL/pib_municipal_anual.parquet` | present | 822.8 KB | 4 | 111,326 | PIB SIDRA |
| `DATASET SOCIOAMBIENTAL/idhm_municipal.parquet` | present | 77.2 KB | 3 | 16,692 | IDHM |
| `DATASET SOCIOAMBIENTAL/gini_municipal.parquet` | present | 66.2 KB | 3 | 16,692 | Gini |
| `DATASET SOCIOAMBIENTAL/densidade_demografica.parquet` | present | 1.4 MB | 4 | 144,821 | Densidade |
| `DATASET SOCIOAMBIENTAL/municipio_uf_regiao.parquet` | present | 135.2 KB | 12 | 5,571 | UF/região |
| `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano.parquet` | present | 543.7 KB | 3 | 144,821 | Pop mun×ano |
| `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano_sexo.parquet` | present | 827.0 KB | 5 | 289,642 | Pop mun×ano×sexo |
| `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano_faixa.parquet` | present | 3.5 MB | 4 | 1,737,852 | Pop mun×ano×faixa |
| `DATASET POPULAÇÃO/dados_populacao_parquet/pop_brasil_2000_2025.parquet` | present | 38.0 MB | 7 | 23,461,002 | Pop micro |
| `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet` | present | 1.41 GB | 8 | 41,882,778 | BR-DWGD diário |
| `DATASET CLIMA/parquets/dados_clima_nasa_diario.parquet` | present | 12.2 MB | 8 | 1,409,048 | NASA diário |
| `DATASET CLIMA/parquets/dados_clima_nasa_retry.parquet` | present | 83.9 MB | 8 | 9,615,961 | NASA retry |
| `DATASET CLIMA/parquets/dados_clima_diario_unificado.parquet` | present | 1.64 GB | 8 | 52,907,787 | Diário unificado |
| `DATASET CLIMA/parquets/dados_clima_semanal.parquet` | present | 1.30 GB | 37 | 7,565,418 | Clima semanal |
| `DATASET CLIMA/parquets/municipios_coords.csv` | present | 145.7 KB | 3 | — | `cod_mun,lat,lon` |
| `DATASET CLIMA/brdwgd_zenodo/Tmax_3.2.3.parquet` | present | 2.02 GB | 4 | 642,710,150 | Zenodo |
| `DATASET CLIMA/brdwgd_zenodo/Tmin_3.2.3.parquet` | present | 2.04 GB | 4 | 642,710,150 | Zenodo |
| `DATASET CLIMA/brdwgd_zenodo/pr_3.2.3.parquet` | present | 2.02 GB | 4 | 771,252,180 | Zenodo |
| `DATASET CLIMA/brdwgd_zenodo/RH_3.2.3.parquet` | present | 1.82 GB | 4 | 642,710,150 | Zenodo |
| `DATASET CLIMA/brdwgd_zenodo/Rs_3.2.3.parquet` | present | 1.82 GB | 4 | 642,710,150 | Zenodo |
| `DATASET CLIMA/brdwgd_zenodo/ETo_3.2.3.parquet` | present | 1.87 GB | 4 | 642,710,150 | Zenodo |

**MISSING count:** 1 (`pib_2022_2023.parquet` na raiz) — intencional.

Reexecutar: `python confirmar_artefatos_meta.py` a partir de `Datasets do Artigo Dengue/`.

---

## 3. PIB path (resolvido)

| Claim | Evidência |
|---|---|
| Arquivo na **raiz** de dados | **MISSING** |
| Arquivo live | `DATASET SOCIOAMBIENTAL/pib_2022_2023.parquet` (3 cols: `cod_mun`, `ano`, `pib_mil_reais`; 11,140 rows) |
| Código CANON | `fase1_pib_2022_2023.py` e `fase3_merge_pib.py` já usam `BASE_DIR / "DATASET SOCIOAMBIENTAL" / "pib_2022_2023.parquet"` |

**Decisão:** sem cópia para a raiz; path canônico = pasta socioambiental. Docs/árvores que sugeriam só o basename na raiz devem citar o path completo.

---

## 4. Notas de schema (footer)

Schemas completos (nomes de colunas) saem do script; resumo útil:

- Principal / backups: 80 / 75 / 79 / 80 cols — alinhado a [[07]] §9 / D-08.
- Clima diário (BR-DWGD / NASA / unificado): `cod_mun`, `date`, `tmax`, `tmin`, `pr`/`rh`/`eto`/`rs` (8 cols).
- Zenodo: `code_muni`, `date`, `name`, `value` (4 cols).
- Coords CSV: `cod_mun`, `lat`, `lon`.

---

## 5. Não-objetivos deste documento

- Stratify / Gate C / papers  
- Agregações epidemiológicas ou leitura de payloads Parquet  
- Quarentena física de diagnósticos (só SUPERSEDED listados)

---

## Notas de versão

| Versão | Data | Conteúdo |
|---|---|---|
| 1.0 | 07/12/2026 | Quarentena `_superseded/`; meta-confirm PyArrow; PIB path = SOCIOAMBIENTAL. |
