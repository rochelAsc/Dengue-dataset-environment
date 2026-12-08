**Projeto**: Dengue Brasil 2000-2025  
**Versão deste documento**: 1.2  
**Data**: 07 de dezembro de 2026  
**Status**: vivo  
**Método**: Gate A static → Gate B smoke → **path formalize + fingerprint** (v1.2). Parquets de produção não mutados neste gate. `BASE_DIR` agora via `Path(__file__)`.  
**Git**: inútil para estes scripts (não rastreados / untracked). Ordem temporal = **mtime + cabeçalho**.

**Cruzamentos**: [[05 - DERIVA DOCUMENTAL]] · [[06 - DICIONÁRIO DE SCRIPTS]] · [[06 - DICIONÁRIO DE SCRIPTS/00XX - INDICE REMISSIVO]] · [[06 - DICIONÁRIO DE SCRIPTS/02XX - BUGS CONHECIDOS]] · [[00 - ESTADO ATUAL DO DATASET]] · [[03 - REPRODUTIBILIDADE]] · [[08 - CONFIRMAÇÃO DE ARTEFATOS]]

---

## 1. Propósito e gates

Este documento é o **ledger vivo** do código on-disk sob `Datasets do Artigo Dengue/` (raiz + subpastas `DATASET *`). Não substitui o dicionário de fichas (`06`) nem o guia operacional (`03`); registra **status de versão**, famílias old→new e evidência estática.

| Gate | Escopo | Estado |
|---|---|---|
| **A — Static** | Inventário, famílias, status, mtimes, paths literais | **feito (v1.0)** |
| **B — Smoke** | `--dry-run` / execuções leves sem mutar artefatos de produção | **feito (v1.1)** — ver §8 |
| **Path + fingerprint** | `Path(__file__)`; verificar_pos 80; DuckDB fingerprints; requirements | **feito (v1.2)** — ver §9 |
| **C — Full** | Pipeline completo + auditoria de artefatos | **posterior** |

Vocabulário de status:

| Status | Significado |
|---|---|
| `CANON` | Candidato a passo de produção na árvore atual (não = “vencedor científico fechado”). |
| `DIAGNOSTIC` | Report-only / não produz artefato de produção (ou só imprime). |
| `SUPERSEDED` | Versão anterior explicitamente substituída; **não rodar**. |
| `RISKY` | Etiqueta primária rara aqui; riscos ficam como anotações `R-*` sobre CANON/SUPERSEDED (`02XX`). |
| `MISSING` | Citado em docs / referenciado por código, **ausente** no disco. |
| `UNCERTAIN` | Evidência estática insuficiente para um único status (ou papel de pipeline em disputa). |

---

## 2. Mapa do pipeline (nomes on-disk)

Paths relativos a `Datasets do Artigo Dengue/`. Onde docs divergem do disco, fica marcado. **Não** promove vencedores de `D-*`.

### 2.1 SINAN

1. `DATASET DENGUE/baixar_sinan_ftp.py` — **CANON** entry on-disk (D-03 **closed**; `extract_sinan_dengue.py` **MISSING**)
2. `DATASET DENGUE/ler_dbc_robusto.py` — fallback de leitura
3. `DATASET DENGUE/dbf_para_parquet_streaming.py`
4. `DATASET DENGUE/inspecionar_schemas.py` (diag)
5. `DATASET DENGUE/harmonizar_sinan.py`
6. `DATASET DENGUE/consolidar_sinan.py`
7. `reconstruir_sinan_v3.py` — **obrigatório** antes do merge (R-01)
8. Diags opcionais: `diagnosticar_cod_mun.py`, `diagnosticar_classificacao.py`

### 2.2 População

1. `DATASET POPULAÇÃO/baixar_população_ftp.py`
2. `DATASET POPULAÇÃO/inspecionar_populacao.py` (diag)
3. `DATASET POPULAÇÃO/processar_populacao.py`
4. `DATASET POPULAÇÃO/verificar_populacao.py` (diag)

### 2.3 Clima R (BR-DWGD original)

1. `teste_brclimr.R` (diag)
2. `DATASET CLIMA/testar_unidades_v2.R` (diag)
3. `DATASET CLIMA/extrair_clima_brdwgd.R`
4. `DATASET CLIMA/backfill_clima_faltantes.py` (R-02)
5. `DATASET CLIMA/corrigir_pr_faltante_v3_geografico.py` (R-04)
6. `DATASET CLIMA/sanity_clima.py` / `diagnostico_clima.py` (diag)

### 2.4 Clima Python (NASA + agregação)

1. `baixar_nasa_power.py` (R-03)
2. `retry_nasa_power.py`
3. `unificar_clima.py`
4. `DATASET CLIMA/agregar_clima_semanal_v2.py` — **nunca** a v1 (R-05)

### 2.5 Socioambiental

1. `DATASET SOCIOAMBIENTAL/extrair_pib_sidra.py`
2. `DATASET SOCIOAMBIENTAL/extrair_idhm_odata.py`
3. `DATASET SOCIOAMBIENTAL/extrair_gini_odata.py`
4. `DATASET SOCIOAMBIENTAL/densidade_demografica.py`
5. `DATASET SOCIOAMBIENTAL/uf_regiao_municipios.py`
6. ~~`_superseded/interpolar_atlas.py`~~ — SUPERSEDED

### 2.6 Merge + fases

1. `merge_final.py`
2. `validacao_v3.py` (diag)
3. `fase1_pib_2022_2023.py`
4. `baixar_brdwgd_zenodo.py`
5. `inspecionar_brdwgd_zenodo.py` / `verificar_names_e_muns.py` (diag)
6. `fase2_merge_brdwgd.py` → artefato `_v2` (promoção por rename fora do script)
7. `investigar_unknown.py` se necessário (diag)
8. `fase3_merge_pib.py` → `_v3`
9. `investigar_pib_zero.py` se necessário (diag)
10. `fase2b_hargreaves.py` → `_v4` (R-07: `--dry-run` primeiro; D-01 closed — sem `input()`)
11. `confirmação_readonly.py` e/ou `verificar_pos_promocao.py` (diag; D-02 closed — expected **80**)

**UNCERTAIN (promoção)**: scripts leem `BASE_PARQUET` = nome principal; qual rename (`_v2`/`_v3`/`_v4` → principal) está “canônico” hoje **sem** auditoria de backups fica aberto (gate C).

---

## 3. Famílias de versão (old → new)

### 3.1 `agregar_clima_semanal` → `_v2`

| Ordem | Path | Status | Evidência |
|---|---|---|---|
| 1 | `_superseded/agregar_clima_semanal.py` | SUPERSEDED (+ R-05) | CDC sábado; `sum` sem `min_count`; IN `brdwgd_diario`; mesmo OUT que v2. |
| 2 | `DATASET CLIMA/agregar_clima_semanal_v2.py` | CANON | “Versão final”; Thursday-based; `soma_com_nan`; IN `diario_unificado`. |

### 3.2 `corrigir_pr_faltante` → `_v2` → `_v3_geografico`

| Ordem | Path | Status | Evidência |
|---|---|---|---|
| 1 | `_superseded/corrigir_pr_faltante.py` | SUPERSEDED | brclimr-Python + vizinho por código IBGE. |
| 2 | `_superseded/corrigir_pr_faltante_v2.py` | SUPERSEDED | Só coluna `pr`; vizinho IBGE; `.bak2`. |
| 3 | `…/corrigir_pr_faltante_v3_geografico.py` | CANON (+ R-04) | Haversine; BUG-CLIMA-001. |

### 3.3 `testar_unidades.R` → `_v2.R`

| Ordem | Path | Status | Evidência |
|---|---|---|---|
| 1 | `_superseded/testar_unidades.R` | SUPERSEDED | `statistics="sum"`. |
| 2 | `…/testar_unidades_v2.R` | DIAGNOSTIC | `mean`/`count`; sem artefato de produção. |

### 3.4 SINAN rebuild → `reconstruir_sinan_v3`

| Ordem | Path | Status | Evidência |
|---|---|---|---|
| 1 | `_superseded/diagnosticar_e_corrigir_sinan.py` | SUPERSEDED | Rebuild com `classificacao_final` + `zfill`. |
| 2 | `_superseded/reconstruir_sinan_correto.py` | SUPERSEDED | Fix cod_mun+sem_not; **sem** `classificar_por_periodo`. |
| 3 | `reconstruir_sinan_v3.py` | CANON | “FINAL”; três eixos; OUT `sinan_semanal_agregado.parquet`. |

### 3.5 Base: `merge_final` → fases `_v2` / `_v3` / `_v4`

| Path | Header / OUT | Status | Nota |
|---|---|---|---|
| `merge_final.py` | principal | CANON (+ R-01) | Seed; rebuild bugado se agregado sumir. |
| `fase2_merge_brdwgd.py` | (v2.2) → `_v2` | CANON | `input()`; D-04 closed both-true (8 BUG-F2 vs 2 late fixes). |
| `fase3_merge_pib.py` | (v2) → `_v3` | CANON | `input()`; Fix 1–4. |
| `fase2b_hargreaves.py` | (v2) → `_v4` | CANON (+ R-07) | `--dry-run`; **sem** `input()` (D-01 closed). |
| `verificar_pos_promocao.py` | expected=**80** | DIAGNOSTIC | D-02 closed. |
| `confirmação_readonly.py` | esperado 80 | DIAGNOSTIC | Match base viva. |

### 3.6 PIB: SIDRA + `fase1` (v4) + `fase3`

| Path | Status | Evidência |
|---|---|---|
| `DATASET SOCIOAMBIENTAL/extrair_pib_sidra.py` | CANON | 2002–2021; D-05 closed (overlap 2010–2021 = validação). |
| `fase1_pib_2022_2023.py` | CANON | Header (v4); só esta versão on-disk. |
| `fase3_merge_pib.py` | CANON | Consome `DATASET SOCIOAMBIENTAL/pib_2022_2023.parquet`. |

### 3.7 Download SINAN: `baixar_sinan_ftp` vs `extract_sinan_dengue`

| Path | Disco | Status | Evidência |
|---|---|---|---|
| `DATASET DENGUE/baixar_sinan_ftp.py` | **PRESENTE** (mtime 2026-10-14) | CANON | Entry on-disk (D-03 closed). |
| `extract_sinan_dengue.py` | **AUSENTE** | MISSING | Legado docs; não executar. |

### 3.8 Atlas: `interpolar_atlas` + `extrair_atlas`

| Path | Status | Evidência |
|---|---|---|
| `_superseded/interpolar_atlas.py` | SUPERSEDED | Substituído por `merge_final.interpolar_idhm_gini()`. |
| `extrair_atlas.py` | MISSING | Só referenciado; ausente. |

---

## 4. Catálogo completo

Raiz de paths: `Datasets do Artigo Dengue/`. Contagens Gate A: **53** on-disk + **2** MISSING citados = **55** linhas.

**Legenda rápida**: `inp`/`dry`/`old` = `input(` / `--dry-run` / path absoluto legado `C:\Users\roche\Documents\Datasets do Artigo Dengue`.

### 4.1 Contagens de status (Gate A)

| Status | N | Notas |
|---|---:|---|
| CANON | 26 | Inclui `baixar_sinan_ftp` (D-03 closed) + produção com `R-*` |
| DIAGNOSTIC | 20 | Report-only / smoke de unidade |
| SUPERSEDED | 7 | Não rodar |
| UNCERTAIN | 0 | (era `baixar_sinan_ftp`; fechado) |
| MISSING | 2 | `extract_sinan_dengue.py`, `extrair_atlas.py` |
| RISKY (etiqueta exclusiva) | 0 | Preferir `R-*` em `02XX` |

Flags (pós path formalize v1.2): `input()` em **3**; `--dry-run` em **4**; path absoluto legado Documents = **0** (era 38/53 no Gate A; coluna `old=` na tabela-mestra abaixo = snapshot Gate A, supersedido).

### 4.2 Tabela-mestra

| Path | Role | Status | Versão | mtime | Outputs / ARQ chave | Notas / links |
|---|---|---|---|---|---|---|
| `baixar_brdwgd_zenodo.py` | Baixa Parquets BR-DWGD Zenodo | CANON | (v2) | 2026-11-09 22:46 | `DATASET CLIMA/brdwgd_zenodo/*_3.2.3.parquet` | old=Y |
| `baixar_nasa_power.py` | Clima diário NASA POWER | CANON | — | 2026-10-19 04:54 | `dados_clima_nasa_diario.parquet` | R-03; old=Y |
| `confirmação_readonly.py` | Confirmação read-only 80 cols | DIAGNOSTIC | — | 2026-11-10 20:25 | (stdout) | vizinho D-02; old=Y |
| `diagnostico_dataset.py` | Diagnóstico report-only | DIAGNOSTIC | — | 2026-11-09 19:13 | (stdout) | old=Y |
| `diagnosticar_classificacao.py` | Investiga con_classi/classi_fin | DIAGNOSTIC | — | 2026-10-19 04:32 | lê harmonizado | → v3; old=Y |
| `diagnosticar_cod_mun.py` | Diagnóstico cod_mun/SEM_NOT | DIAGNOSTIC | — | 2026-10-19 04:22 | lê SINAN + agg | → v3; old=Y |
| `_superseded/diagnosticar_e_corrigir_sinan.py` | Diag + rebuild parcial | SUPERSEDED | — | 2026-10-19 04:16 | `sinan_semanal_agregado.parquet` | → `reconstruir_sinan_v3` |
| `fase1_pib_2022_2023.py` | PIB IBGE 2022–2023 | CANON | (v4) | 2026-11-09 21:24 | `DATASET SOCIOAMBIENTAL/pib_2022_2023.parquet` | dry=Y |
| `fase2_merge_brdwgd.py` | Merge BR-DWGD na base | CANON | (v2.2) | 2026-11-10 00:52 | `…_v2.parquet` | inp+dry; D-04; old=Y |
| `fase2b_hargreaves.py` | ETo Hargreaves 2024-W12+ | CANON | (v2) | 2026-11-10 20:20 | `…_v4.parquet` | dry; sem input (D-01/R-07); old=Y |
| `fase3_merge_pib.py` | Merge PIB na base | CANON | (v2) | 2026-11-10 01:02 | `…_v3.parquet` | inp+dry; old=Y |
| `inspecionar_brdwgd_zenodo.py` | Diag Zenodo read-only | DIAGNOSTIC | (v2) | 2026-11-10 00:33 | (stdout) | old=Y |
| `investigar_pib_zero.py` | Células pib≤0 na v3 | DIAGNOSTIC | — | 2026-11-10 01:21 | lê `_v3` | old=Y |
| `investigar_unknown.py` | Células eto_source unknown | DIAGNOSTIC | — | 2026-11-10 00:50 | lê `_v2` | old=Y |
| `merge_final.py` | Merge SINAN+Pop+Clima+Socio | CANON | — | 2026-10-19 04:12 | `base_analitica_…parquet` | R-01; old=Y |
| `_superseded/reconstruir_sinan_correto.py` | Rebuild sem classif. período | SUPERSEDED | — | 2026-10-19 04:23 | `sinan_semanal_agregado.parquet` | → v3 |
| `reconstruir_sinan_v3.py` | Rebuild FINAL SINAN | CANON | v3 (filename) | 2026-10-19 04:35 | `sinan_semanal_agregado.parquet` | BUG-SINAN-*; old=Y |
| `retry_nasa_power.py` | Retry NASA faltantes | CANON | — | 2026-10-19 05:53 | `dados_clima_nasa_retry.parquet` | BUG-CLIMA-002; old=Y |
| `teste_brclimr.R` | Smoke brclimr | DIAGNOSTIC | — | 2026-11-09 22:34 | (stdout) | old=N |
| `unificar_clima.py` | BR-DWGD + NASA + retry | CANON | — | 2026-10-19 12:05 | `dados_clima_diario_unificado.parquet` | → agregar_v2; old=Y |
| `validacao_v3.py` | Validação v3 read-only | DIAGNOSTIC | Validação v3 | 2026-10-19 04:50 | (stdout) | fronteira prod/diag no `06`; old=Y |
| `verificar_fontes_v2.py` | Disponibilidade de fontes | DIAGNOSTIC | `_v2` filename | 2026-11-09 19:49 | (stdout) | old=Y |
| `verificar_names_e_muns.py` | Names/muns Zenodo | DIAGNOSTIC | — | 2026-11-10 00:36 | (stdout) | old=Y |
| `verificar_pos_promocao.py` | Check pós-promo (80) | DIAGNOSTIC | — | 2026-11-10 00:56 | (stdout) | D-02 closed; old→Path(__file__) |
| `_superseded/agregar_clima_semanal.py` | Agregação semanal v1 | SUPERSEDED | — | 2026-10-15 09:35 | `dados_clima_semanal.parquet` | R-05 |
| `DATASET CLIMA/agregar_clima_semanal_v2.py` | Agregação semanal final | CANON | “versão final” | 2026-10-19 12:10 | `dados_clima_semanal.parquet` | old=Y |
| `DATASET CLIMA/backfill_clima_faltantes.py` | Backfill 6 muns | CANON | — | 2026-10-15 09:30 | `dados_clima_brdwgd_diario.parquet` | R-02; old=Y |
| `_superseded/corrigir_pr_faltante.py` | Correção pr v1 | SUPERSEDED | — | 2026-10-15 09:51 | muta diário + `.bak2` | → v3 |
| `_superseded/corrigir_pr_faltante_v2.py` | Correção pr v2 | SUPERSEDED | `_v2` | 2026-10-15 09:55 | muta diário | → v3 |
| `DATASET CLIMA/corrigir_pr_faltante_v3_geografico.py` | Correção pr haversine | CANON | `_v3` | 2026-10-15 10:02 | muta diário | R-04; old=Y |
| `DATASET CLIMA/diagnostico_clima.py` | Diag clima BR-DWGD | DIAGNOSTIC | — | 2026-10-15 09:42 | (stdout) | old=Y |
| `DATASET CLIMA/extrair_clima_brdwgd.R` | Extração brclimr | CANON | — | 2026-10-14 20:42 | `dados_clima_brdwgd_diario.parquet` | R-06; old=Y |
| `DATASET CLIMA/sanity_clima.py` | Sanity diário+semanal | DIAGNOSTIC | — | 2026-10-15 09:49 | (stdout) | old=Y |
| `_superseded/testar_unidades.R` | Teste unidades v1 | SUPERSEDED | — | 2026-10-14 19:18 | (stdout) | → `_v2` |
| `DATASET CLIMA/testar_unidades_v2.R` | Teste unidades mean/count | DIAGNOSTIC | `_v2` | 2026-10-14 19:33 | (stdout) | old=N |
| `DATASET DENGUE/baixar_sinan_ftp.py` | Download FTP SINAN | CANON | — | 2026-10-14 14:52 | `dados_sinan_dengue_ftp/` | D-03 closed; old=N |
| `DATASET DENGUE/consolidar_sinan.py` | Consolida harmonizados | CANON | — | 2026-10-14 17:41 | `sinan_dengue_2000_2025_harmonizado.parquet` | inp=Y; old=N |
| `DATASET DENGUE/dbf_para_parquet_streaming.py` | DBF→Parquet streaming | CANON | — | 2026-10-14 16:16 | `dados_sinan_parquet/` | old=N |
| `DATASET DENGUE/harmonizar_sinan.py` | Harmoniza microdados | CANON | — | 2026-10-14 17:28 | `dados_sinan_harmonizado/` | limitação classi → v3; old=N |
| `DATASET DENGUE/inspecionar_schemas.py` | Schemas anuais SINAN | DIAGNOSTIC | — | 2026-10-14 17:19 | (stdout) | old=N |
| `DATASET DENGUE/ler_dbc_robusto.py` | Leitura robusta DBC | CANON | — | 2026-10-14 15:09 | `dados_sinan_dbf/` + parquet | fallback; old=N |
| `DATASET DENGUE/script_verificacao.py` | Diag PySUS FTP | DIAGNOSTIC | — | 2026-10-14 14:51 | (stdout) | old=N |
| `DATASET DENGUE/script_verificacao_dbf.py` | Integridade DBF | DIAGNOSTIC | — | 2026-10-14 16:01 | (stdout) | old=N |
| `DATASET POPULAÇÃO/baixar_população_ftp.py` | Download POPSVS | CANON | — | 2026-10-14 17:50 | `dados_populacao_ftp/` | nome c/ acento; old=N |
| `DATASET POPULAÇÃO/inspecionar_populacao.py` | Inspeção DBFs pop | DIAGNOSTIC | — | 2026-10-14 17:53 | (stdout) | old=N |
| `DATASET POPULAÇÃO/processar_populacao.py` | Pipeline pop Parquets | CANON | — | 2026-10-14 17:55 | `dados_populacao_parquet/` | R-08; old=N |
| `DATASET POPULAÇÃO/verificar_populacao.py` | Total BR por ano | DIAGNOSTIC | — | 2026-10-14 18:19 | (stdout) | old=N |
| `DATASET SOCIOAMBIENTAL/densidade_demografica.py` | Densidade demográfica | CANON | — | 2026-10-19 03:43 | `densidade_demografica.parquet` | old=Y |
| `DATASET SOCIOAMBIENTAL/extrair_gini_odata.py` | Gini OData | CANON | — | 2026-10-19 03:36 | `gini_municipal.parquet` | old=Y |
| `DATASET SOCIOAMBIENTAL/extrair_idhm_odata.py` | IDHM OData | CANON | — | 2026-10-19 03:35 | `idhm_municipal.parquet` | old=Y |
| `DATASET SOCIOAMBIENTAL/extrair_pib_sidra.py` | PIB SIDRA 5938 | CANON | 2002–2021 | 2026-10-19 01:08 | `pib_municipal_anual.parquet` | D-05; old=Y |
| `_superseded/interpolar_atlas.py` | Interpola Atlas | SUPERSEDED | — | 2026-10-19 01:10 | `atlas_interpolado.parquet` | `extrair_atlas` MISSING |
| `DATASET SOCIOAMBIENTAL/uf_regiao_municipios.py` | UF/região IBGE | CANON | — | 2026-10-19 03:44 | `municipio_uf_regiao.parquet` | old=Y |
| `extract_sinan_dengue.py` | (citado como download+PySUS) | MISSING | — | — | — | D-03; ficha em `06` desatualizada vs disco |
| `extrair_atlas.py` | (pred. de interpolar_atlas) | MISSING | — | — | — | só referenciado |

---

## 5. Cruzamentos documentais

| Documento | Papel vs este ledger |
|---|---|
| [[05 - DERIVA DOCUMENTAL]] | D-01…D-09 **closed** (v1.3). |
| [[06 - DICIONÁRIO DE SCRIPTS]] | Fichas; badges alinhados a D-03/D-02/path. |
| [[06 - DICIONÁRIO DE SCRIPTS/00XX - INDICE REMISSIVO]] | Índice; entry SINAN = `baixar_sinan_ftp`. |
| [[06 - DICIONÁRIO DE SCRIPTS/02XX - BUGS CONHECIDOS]] | `BUG-*`, `R-*`, `A-*`. |
| [[03 - REPRODUTIBILIDADE]] | Paths relativos; `baixar_*`; `requirements.txt`; sem junction. |
| [[00 - ESTADO ATUAL DO DATASET]] | Fingerprint backups (v3=**80**). |

---

## 6. Derivas (adjudicadas v1.2)

Todas as entradas D-01…D-09 estão **closed** em [[05 - DERIVA DOCUMENTAL]] (decisão + evidência). Resumo:

| ID | Decisão curta |
|---|---|
| D-01 | Handoff prompt errado; código tem `--dry-run`, sem `input()`. |
| D-02 | Checker `expected=80` + `pib_source`; live OK. |
| D-03 | Entry = `baixar_sinan_ftp`; `extract_*` MISSING. |
| D-04 | Both-true: 8 BUG-F2 em `02XX` vs 2 late fixes no header v2.2. |
| D-05 | Both-true: SIDRA 2002–2021; 2010–2021 = overlap validação. |
| D-06 | Layout = `Artigos Dengue/docs` + `historico`. |
| D-07 | Não reivindicar 2025-W53 sob CDC standard. |
| D-08 | Fingerprint: v1=75, v2=79, v3=**80**, principal=80; v3≠principal por col_hash. |
| D-09 | Path formalize: 0 hardcodes; smoke sem junction. |

---

## 7. Não-objetivos / próximos gates

**Feito em v1.2 (fora do Gate B original)**

- Path formalize permanente (`Path(__file__)`); **sem** junction.
- Fingerprint principal + backups; `requirements.txt`.
- Fechamento D-01…D-09 + sync docs `00`–`07` / `03` / README.

**Ainda posterior**

- **C (full)**: pipeline completo + auditoria de artefatos / promoção.
- Papers / estratificação.

---


## 8. Gate B — Smoke log (07/12/2026)

**Resultado**: **DONE** (compile + dry-runs + readonly). Junction **temporário** só como ponte pós-move; removido ao fim.

### 8.1 Ambiente

| Item | Valor |
|---|---|
| Python | 3.14.6 |
| duckdb | 1.5.6 |
| pandas | 2.3.3 |
| pyarrow | 25.0.0 |
| Host | Windows (`RCHL-DSKTP` via `diagnostico_dataset`) |

R **não** executado neste gate.

### 8.2 `py_compile`

| Escopo | Resultado |
|---|---|
| Todos os `.py` sob `Datasets do Artigo Dengue/` (recursivo) | **49/49 PASS**, 0 FAIL |

(53 on-disk Gate A = 49 `.py` + 4 `.R`; compile cobre só Python.)

### 8.3 Ponte de path (temporária)

| Campo | Valor |
|---|---|
| Link | `C:\Users\roche\Documents\Datasets do Artigo Dengue` |
| Target | `…\Github\Dengue-dataset-environment\Datasets do Artigo Dengue` |
| Método | `mklink /J` |
| Principal via link | OK (`base_analitica_dengue_2000_2025.parquet` resolve) |
| Cleanup | `rmdir` no link após o smoke — **obrigatório**; não é política permanente |

### 8.4 Dry-runs (CWD = raiz de dados; só `--dry-run`)

| Script | Exit | Notas |
|---|---:|---|
| `fase1_pib_2022_2023.py --dry-run` | 0 | Download/parse IBGE em memória; `[DRY-RUN] Nada foi salvo` |
| `fase2_merge_brdwgd.py --dry-run` | 0 | Sem `input()`; `[DRY-RUN] Nada foi salvo.` |
| `fase3_merge_pib.py --dry-run` | 0 | Sem `input()`; schema dry-run reportou **81** cols (ATENCAO) — rebase sobre principal já com `pib_source`; **não** fecha D-* |
| `fase2b_hargreaves.py --dry-run` | 0 | Sem prompt; `[DRY-RUN] Nada foi salvo.` |

**Parquets de produção**: mtimes do principal + `_v1/_v2/_v3_backup` **inalterados**; nenhum `_v2/_v3/_v4` novo criado.

### 8.5 Read-only vs doc `00`

| Script | Exit | Evidência |
|---|---:|---|
| `confirmação_readonly.py` | 0 | **80** cols, **7.604.415** linhas, **21.587.091** casos — match `00` |
| `verificar_pos_promocao.py` | 0 | rows/casos OK; **AVISO** schema esperado 79 / obtido 80 (D-02 live) |
| `diagnostico_dataset.py` | 0 | Report-only; base 80 cols; `[MISS]` path pop sem acento (`POPULACAO` vs `POPULAÇÃO`) — nota operacional |

### 8.6 BLOCKED

Nenhum. Junction criada com sucesso; dry-runs e readonly completaram.

> **Supersedido por §9**: path formalize remove a necessidade de junction; re-smoke sem ponte.

---

## 9. Path formalize + fingerprint (07/12/2026)

Merge dos WIP `_wip_path_formalize.md` e `_wip_fingerprint.md` (removidos após assembly).

### 9.1 Path formalize (D-09 closed)

| Item | Resultado |
|---|---|
| Scripts tocados | **38** `.py`/`.R` sob `Datasets do Artigo Dengue/` |
| Root scripts | `BASE_DIR = Path(__file__).resolve().parent` |
| Nested `DATASET */` | `BASE_DIR = Path(__file__).resolve().parents[1]` |
| R (`extrair_clima_brdwgd.R`) | `--file=` / `SCRIPT_DIR` → `BASE_DIR = ..` |
| Hardcodes `C:\Users\roche\Documents\Datasets…` restantes | **0** |
| Path / junction antigo | **ABSENT** (não recriar) |

**Re-smoke** (CWD = `Datasets do Artigo Dengue`, **sem** junction): `fase1/2/2b/3 --dry-run` exit 0; `confirmação_readonly` 80/7604415/21587091; `verificar_pos_promocao` schema `[OK] 80` + `pib_source` (D-02 closed).

### 9.2 Fingerprint (D-08 closed)

| File | ncols | nrows | SUM(casos) | col_hash[:16] |
|---|---:|---:|---:|---|
| `base_analitica_dengue_2000_2025.parquet` | **80** | 7_604_415 | 21_587_091 | `07d18892062babf9` |
| `…_v1_backup.parquet` | **75** | 7_604_415 | 21_587_091 | `b59a5bf00d0652fe` |
| `…_v2_backup.parquet` | **79** | 7_604_415 | 21_587_091 | `be107ea032a1bb6c` |
| `…_v3_backup.parquet` | **80** | 7_604_415 | 21_587_091 | `0a4a17723bbf2a6f` |
| `sinan_semanal_agregado.parquet` | 24 | 1_323_461 | 21_587_091 | `e04a82399eae50a4` |

**Truth vs docs antigos:** v3 é **80** cols (não 79). Mesmo ncols que o principal, **col_hash diferente** (schema/ordem; principal pós-Hargreaves com `hargreaves_calibrado` em `eto_source`).

**Flags principais (eto / pib / clima):** ver `00` §3; contagens fingerprint batem com docs vivos.

### 9.3 Intermediários / accent

- `brdwgd_semanal_2020_2024.parquet`, `sinan_semanal_agregado.parquet`: PRESENT.
- `pib_2022_2023.parquet` na raiz de dados: **MISSING** (vive em `DATASET SOCIOAMBIENTAL/`).
- Pasta real: `DATASET POPULAÇÃO` (com acento). `diagnostico_dataset.py` path typo `POPULACAO` → **FIXED**.

### 9.4 Requirements

Repo-root `requirements.txt`: Python 3.14.x; `duckdb==1.5.6`, `pandas==2.3.3`, `pyarrow==25.0.0`. R não smoked.

---

## Apêndice A — Evidência condensada (Gate A)

Evidência mestra e famílias foram montadas a partir dos rascunhos `_wip_07_evidencia.md` e `_wip_07_familias.md` (passagem 07/12/2026) e **fundidas aqui**. Os WIP foram removidos após a assembly.

| Pasta | N on-disk |
|---|---:|
| `(root)` | 24 |
| `DATASET CLIMA/` | 11 |
| `DATASET DENGUE/` | 8 |
| `DATASET POPULAÇÃO/` | 4 |
| `DATASET SOCIOAMBIENTAL/` | 6 |
| **Total** | **53** |

**Sem** path absoluto legado (15): `testar_unidades.R`, `testar_unidades_v2.R`, todos os 8 sob `DATASET DENGUE/`, todos os 4 sob `DATASET POPULAÇÃO/`, `teste_brclimr.R`.

**`input()` (3)**: `fase2_merge_brdwgd.py`, `fase3_merge_pib.py`, `DATASET DENGUE/consolidar_sinan.py`.  
**`--dry-run` (4)**: `fase1_pib_2022_2023.py`, `fase2_merge_brdwgd.py`, `fase2b_hargreaves.py`, `fase3_merge_pib.py`.

---

## Notas de versão

| Versão | Data | Conteúdo |
|---|---|---|
| 1.3 | 07/12/2026 | SUPERSEDED → `_superseded/`; PIB path = `DATASET SOCIOAMBIENTAL/`; ver [[08 - CONFIRMAÇÃO DE ARTEFATOS]]. |
| 1.2 | 07/12/2026 | §9 path formalize (0 hardcodes; smoke sem junction) + fingerprint (v3=80); D-01…D-09 closed; `baixar_sinan_ftp` CANON; verificar_pos 80; requirements. |
| 1.1 | 07/12/2026 | Gate B smoke: env; 49/49 `py_compile`; junction temporário; 4× dry-run PASS; readonly vs `00`; D-09 leftover; D-02 live 79 vs 80. |
| 1.0 | 07/12/2026 | Assembly Gate A: ledger 53+2 MISSING; famílias; D-03 factual; D-09 paths. |

---

**Fim do documento 07 — HISTÓRICO E CATÁLOGO DE CÓDIGO.**
