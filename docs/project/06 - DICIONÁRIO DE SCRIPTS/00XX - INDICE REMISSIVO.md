
# Índice remissivo — Dicionário de scripts

**Documento vivo (fichas completas)**: [`../06 - DICIONÁRIO DE SCRIPTS.md`](../06%20-%20DICIONÁRIO%20DE%20SCRIPTS.md)  
**Catálogo / famílias (Gate A)**: [`../07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md`](../07%20-%20HISTÓRICO%20E%20CATÁLOGO%20DE%20CÓDIGO.md)  
**Bugs conhecidos**: [`02XX - BUGS CONHECIDOS.md`](02XX%20-%20BUGS%20CONHECIDOS.md)  
**Derivas documentais (canônico)**: [`../05 - DERIVA DOCUMENTAL.md`](../05%20-%20DERIVA%20DOCUMENTAL.md)  
**Shards R1–R9 + `01XX` (supersedidos)**: [`archive/`](archive/) — não editar; usar só para auditoria histórica.

Índice alfabético de scripts catalogados. Gate A (07/12/2026): **53** on-disk + **2** MISSING citados (`extract_sinan_dengue`, `extrair_atlas`) — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]]. A ordenação ignora acentos e maiúsculas. Coluna "Status" abaixo ainda usa vocabulário legado do índice (`ativa`/`descartada`/…); badges CANON/SUPERSEDED/MISSING do ledger `07` prevalecem em caso de dúvida.

### Índice alfabético

| # | Script | Seção | Tipo | Status |
|---|---|---|---|---|
| 1 | `_superseded/agregar_clima_semanal.py` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED (v1) — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 2 | `agregar_clima_semanal_v2.py` | Pipeline original — Clima Python | completa | ativa |
| 3 | `backfill_clima_faltantes.py` | Pipeline original — Clima Python | completa | ativa |
| 4 | `baixar_brdwgd_zenodo.py` | Fase 2 — BR-DWGD | completa | ativa |
| 5 | `baixar_nasa_power.py` | Pipeline original — Clima Python | completa | ativa |
| 6 | `baixar_população_ftp.py` | Pipeline original — População | completa | ativa |
| 7 | `baixar_sinan_ftp.py` | Pipeline SINAN / D-03 closed | — | PRESENTE / CANON entry on-disk — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 8 | `confirmação_readonly.py` | Fase 0 extra — Diagnósticos | completa | diagnóstico |
| 9 | `consolidar_sinan.py` | Pipeline original — SINAN | completa | ativa |
| 10 | `_superseded/corrigir_pr_faltante.py` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED (v1) — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 11 | `_superseded/corrigir_pr_faltante_v2.py` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED (v2) — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 12 | `corrigir_pr_faltante_v3_geografico.py` | Pipeline original — Clima Python | completa | ativa |
| 13 | `dbf_para_parquet_streaming.py` | Pipeline original — SINAN | completa | ativa |
| 14 | `densidade_demografica.py` | Pipeline original — Socioambiental | completa | ativa |
| 15 | `diagnostico_clima.py` | Fase 0 extra — Diagnósticos | completa | diagnóstico |
| 16 | `diagnostico_dataset.py` | Fase 0 — Diagnóstico | completa | diagnóstico |
| 17 | `diagnosticar_classificacao.py` | Apêndice — Versões anteriores / descartados | curta | diagnóstico |
| 18 | `diagnosticar_cod_mun.py` | Apêndice — Versões anteriores / descartados | curta | diagnóstico |
| 19 | `_superseded/diagnosticar_e_corrigir_sinan.py` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 20 | `extract_sinan_dengue.py` | Pipeline original — SINAN | completa | MISSING (D-03 closed; não executar) |
| 21 | `extrair_clima_brdwgd.R` | Pipeline original — Clima R | completa | ativa |
| 22 | `extrair_gini_odata.py` | Pipeline original — Socioambiental | completa | ativa |
| 23 | `extrair_idhm_odata.py` | Pipeline original — Socioambiental | completa | ativa |
| 24 | `extrair_pib_sidra.py` | Pipeline original — Socioambiental | completa | ativa |
| 25 | `fase1_pib_2022_2023.py` | Fase 1 — PIB 2022-2023 | completa | ativa |
| 26 | `fase2_merge_brdwgd.py` | Fase 2 — BR-DWGD | completa | ativa |
| 27 | `fase2b_hargreaves.py` | Fase 2b — Hargreaves | completa | ativa |
| 28 | `fase3_merge_pib.py` | Fase 3 — Merge PIB | completa | ativa |
| 29 | `harmonizar_sinan.py` | Pipeline original — SINAN | completa | ativa (com limitação) |
| 30 | `inspecionar_brdwgd_zenodo.py` | Fase 0 — Diagnóstico | completa | diagnóstico |
| 31 | `inspecionar_populacao.py` | Fase 0 extra — Diagnósticos | completa | diagnóstico |
| 32 | `inspecionar_schemas.py` | Fase 0 extra — Diagnósticos | completa | diagnóstico |
| 33 | `_superseded/interpolar_atlas.py` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 34 | `investigar_pib_zero.py` | Fase 0 — Diagnóstico | completa | diagnóstico |
| 35 | `investigar_unknown.py` | Fase 0 — Diagnóstico | completa | diagnóstico |
| 36 | `ler_dbc_robusto.py` | Pipeline original — SINAN | completa | ativa (fallback) |
| 37 | `merge_final.py` | Pipeline original — Socioambiental | completa | ativa |
| 38 | `processar_populacao.py` | Pipeline original — População | completa | ativa |
| 39 | `_superseded/reconstruir_sinan_correto.py` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 40 | `reconstruir_sinan_v3.py` | Pipeline original — SINAN | completa | ativa |
| 41 | `retry_nasa_power.py` | Pipeline original — Clima Python | completa | ativa |
| 42 | `sanity_clima.py` | Fase 0 extra — Diagnósticos | completa | diagnóstico |
| 43 | `script_verificacao.py` | Apêndice — Versões anteriores / descartados | curta | diagnóstico |
| 44 | `script_verificacao_dbf.py` | Apêndice — Versões anteriores / descartados | curta | diagnóstico |
| 45 | `_superseded/testar_unidades.R` | Apêndice — Versões anteriores / descartados | curta | SUPERSEDED (v1) — ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] |
| 46 | `testar_unidades_v2.R` | Pipeline original — Clima R | completa | diagnóstico |
| 47 | `teste_brclimr.R` | Pipeline original — Clima R | completa | diagnóstico |
| 48 | `uf_regiao_municipios.py` | Pipeline original — Socioambiental | completa | ativa |
| 49 | `unificar_clima.py` | Pipeline original — Clima Python | completa | ativa |
| 50 | `validacao_v3.py` | Pipeline original — Socioambiental | completa | ativa (diagnóstico) |
| 51 | `verificar_fontes_v2.py` | Fase 0 extra — Diagnósticos | completa | diagnóstico |
| 52 | `verificar_names_e_muns.py` | Fase 0 — Diagnóstico | completa | diagnóstico |
| 53 | `verificar_populacao.py` | Apêndice — Versões anteriores / descartados | curta | diagnóstico |
| 54 | `verificar_pos_promocao.py` | Fase 0 — Diagnóstico | completa | diagnóstico |

---

### Índice por status

#### Scripts de produção ativos (30)

Scripts que compõem o pipeline oficial. Ordem alfabética.

| Script | Seção |
|---|---|
| `agregar_clima_semanal_v2.py` | Pipeline original — Clima Python |
| `backfill_clima_faltantes.py` | Pipeline original — Clima Python |
| `baixar_brdwgd_zenodo.py` | Fase 2 — BR-DWGD |
| `baixar_nasa_power.py` | Pipeline original — Clima Python |
| `baixar_população_ftp.py` | Pipeline original — População |
| `consolidar_sinan.py` | Pipeline original — SINAN |
| `corrigir_pr_faltante_v3_geografico.py` | Pipeline original — Clima Python |
| `dbf_para_parquet_streaming.py` | Pipeline original — SINAN |
| `densidade_demografica.py` | Pipeline original — Socioambiental |
| ~~`extract_sinan_dengue.py`~~ (MISSING — ver `07` / D-03) | Pipeline original — SINAN |
| `extrair_clima_brdwgd.R` | Pipeline original — Clima R |
| `extrair_gini_odata.py` | Pipeline original — Socioambiental |
| `extrair_idhm_odata.py` | Pipeline original — Socioambiental |
| `extrair_pib_sidra.py` | Pipeline original — Socioambiental |
| `fase1_pib_2022_2023.py` | Fase 1 — PIB 2022-2023 |
| `fase2_merge_brdwgd.py` | Fase 2 — BR-DWGD |
| `fase2b_hargreaves.py` | Fase 2b — Hargreaves |
| `fase3_merge_pib.py` | Fase 3 — Merge PIB |
| `harmonizar_sinan.py` | Pipeline original — SINAN |
| `ler_dbc_robusto.py` | Pipeline original — SINAN |
| `merge_final.py` | Pipeline original — Socioambiental |
| `processar_populacao.py` | Pipeline original — População |
| `reconstruir_sinan_v3.py` | Pipeline original — SINAN |
| `retry_nasa_power.py` | Pipeline original — Clima Python |
| `uf_regiao_municipios.py` | Pipeline original — Socioambiental |
| `unificar_clima.py` | Pipeline original — Clima Python |
| `validacao_v3.py` | Pipeline original — Socioambiental |

Nota: `validacao_v3.py` é diagnóstico. `ler_dbc_robusto.py` = fallback DBC. `extract_sinan_dengue.py` = **MISSING**; `baixar_sinan_ftp.py` = entry on-disk (D-03 **closed**).

#### Scripts de diagnóstico (13)

Scripts report-only. Não alteram dados de produção. Ordem alfabética.

| Script | Seção |
|---|---|
| `confirmação_readonly.py` | Fase 0 extra — Diagnósticos |
| `diagnostico_clima.py` | Fase 0 extra — Diagnósticos |
| `diagnostico_dataset.py` | Fase 0 — Diagnóstico |
| `diagnosticar_classificacao.py` | Apêndice — Versões anteriores / descartados |
| `diagnosticar_cod_mun.py` | Apêndice — Versões anteriores / descartados |
| `inspecionar_brdwgd_zenodo.py` | Fase 0 — Diagnóstico |
| `inspecionar_populacao.py` | Fase 0 extra — Diagnósticos |
| `inspecionar_schemas.py` | Fase 0 extra — Diagnósticos |
| `investigar_pib_zero.py` | Fase 0 — Diagnóstico |
| `investigar_unknown.py` | Fase 0 — Diagnóstico |
| `sanity_clima.py` | Fase 0 extra — Diagnósticos |
| `script_verificacao.py` | Apêndice — Versões anteriores / descartados |
| `script_verificacao_dbf.py` | Apêndice — Versões anteriores / descartados |
| `testar_unidades_v2.R` | Pipeline original — Clima R |
| `teste_brclimr.R` | Pipeline original — Clima R |
| `verificar_fontes_v2.py` | Fase 0 extra — Diagnósticos |
| `verificar_names_e_muns.py` | Fase 0 — Diagnóstico |
| `verificar_populacao.py` | Apêndice — Versões anteriores / descartados |
| `verificar_pos_promocao.py` | Fase 0 — Diagnóstico |

Nota: a lista tem 19 entradas (a contagem "13" do texto é imprecisa; o correto é 19 diagnósticos, alguns dos quais produzem artefato de diagnóstico).

#### Scripts descartados / SUPERSEDED (7)

Scripts substituídos por versões mais recentes. Não rodar. Detalhe: [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]].

| Script | Substituto |
|---|---|
| `_superseded/agregar_clima_semanal.py` | `agregar_clima_semanal_v2.py` |
| `_superseded/corrigir_pr_faltante.py` | `corrigir_pr_faltante_v3_geografico.py` |
| `_superseded/corrigir_pr_faltante_v2.py` | `corrigir_pr_faltante_v3_geografico.py` |
| `_superseded/diagnosticar_e_corrigir_sinan.py` | `reconstruir_sinan_v3.py` |
| `_superseded/interpolar_atlas.py` | interpolação em `merge_final.py` |
| `_superseded/reconstruir_sinan_correto.py` | `reconstruir_sinan_v3.py` |
| `_superseded/testar_unidades.R` | `testar_unidades_v2.R` |

#### Scripts MISSING / presença (D-03 closed)

| Script | Disco | Nota |
|---|---|---|
| `baixar_sinan_ftp.py` | **PRESENTE** (`DATASET DENGUE/`) | Entry on-disk do download SINAN |
| `extract_sinan_dengue.py` | **MISSING** | Legado docs; não executar |
| `extrair_atlas.py` | **MISSING** | Pred. de `interpolar_atlas` (SUPERSEDED) |

---

### Índice por fase do pipeline (execução)

Ordem de execução (não alfabética), para referência cruzada com o `../03 - REPRODUTIBILIDADE.md`.

**Fase 0 — Diagnóstico (antes de cada fase nova)**
- `verificar_fontes_v2.py`
- `diagnostico_dataset.py`
- `confirmação_readonly.py`
- `verificar_pos_promocao.py`

**Pipeline SINAN**
1. `baixar_sinan_ftp.py` (D-03 **closed**) — `extract_sinan_dengue.py` **MISSING**; fallback de leitura: `ler_dbc_robusto.py`
2. `dbf_para_parquet_streaming.py`
3. `harmonizar_sinan.py`
4. `consolidar_sinan.py`
5. `reconstruir_sinan_v3.py`

**Pipeline População**
1. `baixar_população_ftp.py`
2. `inspecionar_populacao.py` (diagnóstico)
3. `processar_populacao.py`

**Pipeline Clima R (BR-DWGD original)**
1. `teste_brclimr.R` (diagnóstico de cobertura)
2. `testar_unidades_v2.R` (diagnóstico de unidades)
3. `extrair_clima_brdwgd.R`

**Pipeline Clima Python (NASA POWER + agregação)**
1. `baixar_nasa_power.py`
2. `retry_nasa_power.py`
3. `backfill_clima_faltantes.py`
4. `corrigir_pr_faltante_v3_geografico.py`
5. `sanity_clima.py` (diagnóstico)
6. `unificar_clima.py`
7. `agregar_clima_semanal_v2.py`

**Pipeline Socioambiental**
1. `extrair_pib_sidra.py`
2. `extrair_idhm_odata.py`
3. `extrair_gini_odata.py`
4. `densidade_demografica.py`
5. `uf_regiao_municipios.py`

**Merge final**
1. `merge_final.py`
2. `validacao_v3.py` (diagnóstico)

**Fase 1 — PIB 2022-2023**
1. `fase1_pib_2022_2023.py`

**Fase 2 — BR-DWGD Zenodo**
1. `baixar_brdwgd_zenodo.py`
2. `inspecionar_brdwgd_zenodo.py` (diagnóstico)
3. `verificar_names_e_muns.py` (diagnóstico)
4. `fase2_merge_brdwgd.py`
5. `investigar_unknown.py` (diagnóstico, se `unknown > 0`)

**Fase 3 — Merge PIB**
1. `fase3_merge_pib.py`
2. `investigar_pib_zero.py` (diagnóstico, se `pib_per_capita <= 0`)

**Fase 2b — Hargreaves**
1. `fase2b_hargreaves.py`

**Diagnósticos finais**
- `inspecionar_schemas.py` (antes de `consolidar_sinan.py`)
- `diagnosticar_cod_mun.py` / `diagnosticar_classificacao.py` (durante o pipeline SINAN)
- `diagnostico_clima.py` (durante o pipeline de clima)
- `verificar_populacao.py` (após `processar_populacao.py`)

---

### Referência cruzada: bugs históricos por script

Scripts com bugs documentados e onde a correção está registrada (fichas no documento vivo; detalhamento LIVE em `02XX - BUGS CONHECIDOS.md`; narrativa legado em `archive/01XX - DETALHAMENTO DE BUGS.md`).

| Script afetado | Bug | Correção | Documentado em |
|---|---|---|---|
| `harmonizar_sinan.py` | `classificacao_final` só reconhece 10-13 (2000-2013 zerado) | `classificar_por_periodo` no `reconstruir_sinan_v3.py` | Ficha de `harmonizar_sinan.py` e de `reconstruir_sinan_v3.py` |
| `reconstruir_sinan_correto.py` | Não refaz a classificação por período | `reconstruir_sinan_v3.py` | Apêndice (fichas curtas) |
| `merge_final.py` | Reconstrução interna do agregado SINAN usa `classificacao_final` bugada | Manter `sinan_semanal_agregado.parquet` (rodar `reconstruir_sinan_v3.py` antes) | Ficha de `merge_final.py` |
| `corrigir_pr_faltante.py` (v1) | Re-extração via `brclimr` Python (não existe) + imputação por código IBGE + remoção de linhas | `corrigir_pr_faltante_v3_geografico.py` (haversine) | Apêndice (fichas curtas) |
| `corrigir_pr_faltante_v2.py` (v2) | Imputação por código IBGE (proxy grosseiro) | `corrigir_pr_faltante_v3_geografico.py` (haversine) | Apêndice (fichas curtas) |
| `agregar_clima_semanal.py` (v1) | CDC sábado-based (`sem_epi=0`) + `sum()` sem `min_count=1` (`pr_sum=0` falso) | `agregar_clima_semanal_v2.py` | Apêndice (fichas curtas) |
| `fase2_merge_brdwgd.py` (v2.1) | `eto_source='unknown'` + `validate()` não checava `unknown` | v2.2: separar `missing_2024_2025` de `missing_brdwgd_gap`; adicionar checagens | Ficha de `fase2_merge_brdwgd.py` |
| `fase3_merge_pib.py` (v1) | `JOIN` com `d.ano_epi` (coluna inexistente); `sanity_*` com `read_parquet`; `* EXCLUDE` ambíguo; `casos_ano` sem filtro | v2 (Fix 1-4) | Ficha de `fase3_merge_pib.py` |
| `baixar_nasa_power.py` | Sem tratamento de 429 (falha em ~700-1.000 municípios) | `retry_nasa_power.py` | Ficha de `retry_nasa_power.py` |
| `extrair_idhm_odata.py` / `extrair_gini_odata.py` | Série PNAD 2012-2024 sem desagregação municipal | Forward-fill de 2010 em `merge_final.py` | Fichas dos dois scripts |
| `verificar_pos_promocao.py` | Esperava 79 cols (era v2) | **Feito**: `expected = 80` + `pib_source` (D-02 closed) | Ficha + [`../05 - DERIVA DOCUMENTAL.md`](../05%20-%20DERIVA%20DOCUMENTAL.md) |

---

### Referência cruzada: scripts com `--dry-run` ou prompt

**Com `--dry-run`** (4):
- `fase1_pib_2022_2023.py`
- `fase2_merge_brdwgd.py`
- `fase2b_hargreaves.py`
- `fase3_merge_pib.py`

**Com prompt de confirmação antes de sobrescrever** (3):
- `fase2_merge_brdwgd.py` (prompt `[s/N]`)
- `fase3_merge_pib.py` (prompt `[s/N]`)
- `consolidar_sinan.py` (prompt `[s/N]`)

**Com `--force`** (1):
- `fase2b_hargreaves.py` (aplica mesmo com R² out-of-sample < 0.60)

**Com `--skip-intermediate`** (1):
- `fase2_merge_brdwgd.py` (não salva `brdwgd_semanal_2020_2024.parquet`)

---

**Fim do índice remissivo.** Gate A: 53 on-disk + 2 MISSING citados. Path formalize: 0 hardcodes absolutos. Documento vivo: `../06 - DICIONÁRIO DE SCRIPTS.md`. Ledger: [`../07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md`](../07%20-%20HISTÓRICO%20E%20CATÁLOGO%20DE%20CÓDIGO.md) §9. Derivas D-01…D-09: **closed** — [`../05 - DERIVA DOCUMENTAL.md`](../05%20-%20DERIVA%20DOCUMENTAL.md).
