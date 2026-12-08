**Projeto**: Dengue Brasil 2000-2025  
**Versão deste documento**: 1.0  
**Data**: 07 de dezembro de 2026  
**Status**: vivo  
**Método**: DuckDB agregações sobre `read_parquet` (streaming SQL; sem pandas full-load; sem mutação).  
**Script**: `Datasets do Artigo Dengue/auditar_lacunas_principal.py`  
**Alvo**: `base_analitica_dengue_2000_2025.parquet`

**Cruzamentos**: [[00 - ESTADO ATUAL DO DATASET]] §6 · [[04 - DICIONÁRIO DE DADOS]] · [[08 - CONFIRMAÇÃO DE ARTEFATOS]] · [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]]

---

## Verdict

**PASS_WITH_NOTES**

| Camada | Resultado |
|---|---|
| Integridade (cols/rows/keys/casos) | **PASS** — idêntico a [[00]] |
| Lacunas documentadas (§6 ETo / PIB / IDHM / W53 / Guamare) | **PASS** — contagens **exatas** vs doc `00` |
| Buracos inesperados estruturais | **Nenhum crítico** |
| Notas | Nulls ~1% em **lags climáticos** (efeito de borda de lag); `populacao_total` NaN ~0,16% (sobretudo semanas de transição); `sinan_status`/`regiao_sigla` nulos alinhados a transição / 1 município sem região |

Reexecutar: `python auditar_lacunas_principal.py` (CWD = `Datasets do Artigo Dengue/` ou path absoluto via script).

---

## 1. Integridade

| Check | Observed | Expected | OK |
|---|---:|---:|:---:|
| ncols | 80 | 80 | yes |
| nrows | 7,604,415 | 7,604,415 | yes |
| municipios | 5,571 | 5,571 | yes |
| SUM(casos_confirmados) | 21,587,091 | 21,587,091 | yes |
| unique `(cod_mun, ano_epi, sem_epi)` | 7,604,415 | = nrows | yes |

**Classificação**: expected / confirmed.

---

## 2. Lacunas documentadas (doc `00` §6) — re-verificação

| Teste | Observed | Expected (00) | Status |
|---|---:|---:|---|
| `eto_sum` null cells | 58,347 | 58,347 | **confirmed** |
| `eto_source=missing_2024_2025` rows | 5,571 | 5,571 | **confirmed** |
| `eto_source=missing_brdwgd_gap` rows | 5,571 | 5,571 | **confirmed** |
| `eto_sum` null ∧ `eto_source=brdwgd_original` | 47,205 | 47,205 | **confirmed** |
| `pib_mil_reais` null cells | 1,191,654 | 1,191,654 | **confirmed** |
| PIB null 100% em 2000 / 2001 / 2024 / 2025 | yes | yes | **confirmed** |
| Guamare/RN 2012 `pib_mil_reais` &lt; 0 | 52 rows | 52 | **confirmed** |
| `idhm` null cells | 20,683 | 20,683 | **confirmed** |
| `gini` null cells | 20,683 | ≈ idhm | **confirmed** |
| Semana 1999-W52 presente | 5,571 | 5,571 | **confirmed** |
| Semana 2026-W01 presente | 5,571 | 5,571 | **confirmed** |

### ETo nulls por `eto_source`

| eto_source | eto_nulls | n |
|---|---:|---:|
| `brdwgd_original` | 47,205 | 6,016,680 |
| `missing_2024_2025` | 5,571 | 5,571 |
| `missing_brdwgd_gap` | 5,571 | 5,571 |
| `hargreaves_calibrado` | 0 | 525,186 |
| `brdwgd_zenodo` | 0 | 1,051,407 |

**Nota PIB 2024 vs 2025:** nulls 289,692 (2024) + 295,263 (2025) = **584,955** (= doc `00` para 2024–2025). 2000+2001 = **590,526**. Residual (~16k) = municípios com PIB intermitente no SIDRA, como documentado.

**Classificação**: expected / confirmed — **sem correção numérica necessária em `00` §6**.

---

## 3. Distribuição de flags (amostra viva)

### `eto_source`

| Value | N |
|---|---:|
| `brdwgd_original` | 6,016,680 |
| `brdwgd_zenodo` | 1,051,407 |
| `hargreaves_calibrado` | 525,186 |
| `missing_2024_2025` | 5,571 |
| `missing_brdwgd_gap` | 5,571 |

`eto_source='unknown'` → **0** (ok; bug histórico não presente na base viva).

### `clima_source`

| Value | N |
|---|---:|
| `brdwgd_original` | 6,016,680 |
| `brdwgd_zenodo` | 1,051,407 |
| `nasa_power` | 536,328 |

### `pib_source`

| Value | N |
|---|---:|
| `sidra_5938` | 5,827,911 |
| `NULL` | 1,191,654 |
| `ibge_2022_2023` | 584,850 |

### `sinan_status` / `is_transition_week`

| sinan_status | N |
|---|---:|
| `consolidated` | 7,298,010 |
| `provisional` | 295,263 |
| `NULL` | 11,142 |

| is_transition_week | N |
|---|---:|
| false | 7,593,273 |
| true | 11,142 |

`NULL` em `sinan_status` = **2 × 5,571** = semanas de transição 1999-W52 e 2026-W01 — **expected**.

---

## 4. Achados “exploratórios” (notas, não falhas)

### 4.1 Lags climáticos com null &gt; 1%

Colunas como `tmed_mean_lag*`, `tmax_mean_lag*`, `tmin_mean_lag*` aparecem com ~1,0–1,2% null. **Esperado**: lags semanais não existem nas primeiras semanas da série / bordas de painel. O script de auditoria marcou isso como `unexpected` por limiar automático &gt;1% fora do conjunto PIB/ETo/IDHM; **nesta revisão humana**: **expected (lag edge)**.

Clima core (`tmax_mean`, `tmin_mean`, `pr_sum`, `rh_mean`, `rs_mean`): nenhum ano com null_pct &gt; 5% fora de 1999/2026; por região tipicamente &lt; 2%.

### 4.2 `populacao_total` null ~0,16% (12,452 células)

Acima de zero, mas pequeno. Concentração compatível com semanas de transição (+ residual). Doc `04` já admite NaN em transição para incidência. **Expected / aceitável** — não é buraco estrutural novo.

### 4.3 `regiao_sigla` NULL (1,365 linhas)

Mesmo null_pct (~0,51%) em várias vars climáticas nessa fatia — um município (ou conjunto mínimo) sem região no join territorial. **Nota para investigação leve futura**; não bloqueia o painel nacional.

---

## 5. Top null profile (referência)

| Column | Nulls | Null % | Classe |
|---|---:|---:|---|
| `pib_mil_reais` / `pib_per_capita` / `pib_source` | 1,191,654 | 15.67 | expected (00 §6.2) |
| climate lag\* (vários) | ~77k–92k | ~1.0–1.2 | expected (lag edge) |
| `tmed_mean` / `rs_mean` / `tmax_mean` / … | ~66k–75k | ~0.9–1.0 | expected (herança clima + transição) |
| `eto_sum` (+ lags) | 58,347 (+) | 0.77 (+) | expected (00 §6.1) |
| `idhm` / `gini` | 20,683 | 0.27 | expected (00 §6.3) |

---

## 6. O que **não** falta (para esta auditoria)

- Nenhuma linha duplicada na chave município×semana  
- Totais de casos e schema alinhados a `00`  
- Lacunas de ETo/PIB/IDHM **não subestimadas nem infladas** vs documentação  
- Sem `eto_source=unknown`  
- Intermediários on-disk já listados em [[08 - CONFIRMAÇÃO DE ARTEFATOS]] (metadata)

---

## 7. Próximos passos sugeridos (fora deste doc)

1. Stratify / slices de análise (agora com lacunas validadas)  
2. Investigar `regiao_sigla` NULL (1,365) se mapas regionais forem críticos  
3. Gate C só se rebuild for necessário  
4. Papers por último  

---

## Notas de versão

| Versão | Data | Conteúdo |
|---|---|---|
| 1.0 | 07/12/2026 | Primeira auditoria DuckDB; §6 confirmado exatamente; lags climáticos anotados como expected. |
