# HANDOFF — Projeto Dengue Brasil 2000–2025

##  Objetivo do projeto

Pesquisa epidemiológica sobre dengue no Brasil em múltiplos níveis (municipal, sub-regional, estadual, regional, nacional) usando dados harmonizados do SINAN + IBGE + INMET/NASA + Atlas. **Período: 2000–2025.**

## 📂 Estrutura de pastas

```
C:\Users\roche\Documents\Datasets do Artigo Dengue\
├── DATASET DENGUE\
│   └── sinan_dengue_2000_2025_harmonizado.parquet
├── DATASET POPULAÇÃO\
│   └── dados_populacao_parquet\
│       ├── pop_brasil_2000_2025.parquet       (38 MB, longa)
│       ├── pop_mun_ano.parquet                 (denominador principal)
│       ├── pop_mun_ano_sexo.parquet
│       └── pop_mun_ano_faixa.parquet
├── DATASET CLIMA\
│   └── parquets\
│       ├── dados_clima_brdwgd_diario.parquet   (2000-01 a 2020-07)
│       ├── dados_clima_nasa_diario.parquet     (712 municípios, 2020-08 a 2025)
│       ├── dados_clima_nasa_retry.parquet      (4.859 municípios, 2020-08 a 2025)
│       ├── dados_clima_diario_unificado.parquet (52,9M registros, 2000-2025)
│       ├── dados_clima_semanal.parquet         (7,57M registros, 37 cols)
│       ├── nasa_retry_progresso.txt
│       └── municipios_coords.csv               (lat/lon 5.571 municípios)
├── DATASET SOCIOAMBIENTAL\
│   ├── pib_municipal_anual.parquet             (2002-2021, 111.326 regs)
│   ├── idhm_municipal.parquet                  (1991/2000/2010, 16.692 regs)
│   ├── gini_municipal.parquet                  (1991/2000/2010, 16.692 regs)
│   ├── densidade_demografica.parquet           (2000-2025, 144.821 regs)
│   └── municipio_uf_regiao.parquet             (5.571 municípios, 12 cols)
├── sinan_semanal_agregado.parquet              (1.323.461 regs, 24 cols)
└── base_analitica_dengue_2000_2025.parquet     (7.604.415 regs, 75 cols, 1,36 GB) ⭐ FINAL
```

## ✅ Status dos datasets (TODOS PRONTOS)

| Dataset | Status | Registros | Período | Cobertura |
|---|---|---|---|---|
| **SINAN (casos)** | ✅ | 26,5M brutos → 21,59M confirmados | 2000-2025 | 99,97% |
| **População** | ✅ | 144.821 (muni×ano) | 2000-2025 | 99,8% |
| **Clima** | ✅ | 7,6M semanal | 2000-2025 | tmax 99,1%, chuva 99,5% |
| **Socioambiental** | ✅ | PIB (76,6%), IDHM/Gini/Densidade (>99,7%) | 2000-2025 | — |
| **BASE FINAL** | ✅ | **7.604.415 × 75 cols** | 2000-2026 (transição CDC) | — |

## 🏆 Validações que passaram (base confiável)

**Série temporal nacional** (após correções):
- 2024: **2.829/100k** (recorde histórico, ~6M casos) ✓
- 2019: 628/100k ✓
- 2015: 650/100k ✓
- 2013: 590/100k ✓

**Incidência por região** (média 2000-2025): CO (726) > SE (543) > S (328) > N (216) > NE (203) ✓

**Sazonalidade regional** (confirmada):
- N: pico sem 8 (fev)
- CO: pico sem 11 (mar)
- S e SE: pico sem 15 (abr)
- NE: pico sem 17 (mai)

**Correlação clima × casos** (agregado nacional, 2010-2020):
- `pr_sum_lag4` × casos: **r = +0,470** ⭐ (assinatura clássica)
- `pr_sum_lag2`: +0,389
- `tmax_mean_lag4`: +0,251

## ⚠️ Bugs resolvidos (para não repetir)

### 1. SINAN — cod_mun com 6→7 dígitos
- **Problema**: códigos de 6 dígitos recebiam `.zfill(7)` → `0110001` em vez de `1100015`
- **Solução**: mapa 6→7 via API IBGE (`reconstruir_sinan_v3.py`)

### 2. SINAN — SEM_NOT com formato misto
- **Problema**: campos vinham como `YYYYWW`, `WWYYYY` ou `YYWW`
- **Solução**: parser que detecta formato por registro

### 3. SINAN — classificação final por período
- **Problema**: 2000-2013 usam códigos `1-4` (confirmado) + `5` (descartado); 2014+ usam `10-13` (confirmado) + `5`
- **Solução**: `classificar_por_periodo()` no `reconstruir_sinan_v3.py`
- **Resultado**: 21,59M confirmados (antes só 15,9M por perder 2000-2013)

### 4. Clima — `pr` 100% NaN em 32 municípios
- **Causa**: falha do `brclimr` para municípios sem estação
- **Solução**: imputação pelo **vizinho geográfico real** (haversine), não por código IBGE
- **Arquivo**: `corrigir_pr_faltante_v3_geografico.py` + `mapa_imputacao_pr.csv`
- **Exceção**: Fernando de Noronha (2605459) — imputado de município a 496 km, documentar

### 5. Clima — cobertura 2021-2025 (gap NASA POWER)
- **Problema**: BR-DWGD só cobre até 2020-07-31
- **Solução**: NASA POWER (rate limit 30 req/min → 4 workers × 8s sleep)
- **Primeira execução falhou 87%** (rate limit), retry funcionou 100%

### 6. NASA POWER não tem ETO
- **`eto_sum` = NaN em 2021-2025** — esperado, documentar
- Alternativa: calcular via Hargreaves se necessário

### 7. Agregação semanal — `sum` retorna 0 quando tudo NaN
- **Solução**: `pr_sum = lambda x: x.sum(min_count=1)` e similar em `eto_sum`

### 8. Bug de encoding no Windows (PowerShell > redirecionamento)
- **Problema**: caracteres `⚠` causam `UnicodeEncodeError` no `cp1252`
- **Solução**: usar apenas ASCII nos `print()`, ou `chcp 65001`

## 🔧 Decisões metodológicas (documentar no artigo)

### Clima
- **BR-DWGD (2000-01 a 2020-07)**: interpolação oficial, `statistics="mean"` (espacial)
- **NASA POWER (2020-08 a 2025)**: ~50 km, R² ~0,95 vs INMET (Correia et al., 2024)
- **32 municípios imputados** por vizinho geográfico (mediana 15,4 km, IQR 9,2–41,2)
- **Exceção**: Fernando de Noronha (2605459) a 496 km — impacto negligível (0,002% da pop)

### SINAN
- **Semana epidemiológica CDC/MMWR** (Thursday-based, domingo a sábado)
- **2000-2013**: códigos antigos de classificação (1-4 confirmado, 5 descartado)
- **2014+**: códigos novos (10-13 confirmado, 5 descartado)
- **Notificações em 1999/W52 e 2026/W1** são transições CDC normais

### Socioambiental
- **PIB (SIDRA 5938)**: 2002-2021 (2022-2023 disponíveis, atualizar se necessário)
- **IDHM/Gini**: interpolação linear entre 1991/2000/2010; após 2010, forward-fill
- **Densidade**: população/área (área de 2010, praticamente estável)

### Merge
- **Grade município × semana**: 7.604.415 linhas
- **Left join**: tudo preenchido onde existe dado, NaN onde falta
- **`incidencia_100k`**: casos_confirmados / população × 100.000

## 📊 Colunas da base final (75 cols)

**Identificação** (5): `cod_mun`, `ano_epi`, `sem_epi`, `uf_sigla`, `regiao_sigla`

**SINAN** (19): `casos_notificados`, `casos_confirmados`, `casos_descartados`, `obitos_dengue`, `obitos_outras`, `hospitalizados`, `casos_sexo_{fem,mas,ign}`, `casos_idade_{menor1,1_4,5_9,10_14,15_19,20_29,30_39,40_49,50_59,60_69,70_79,80mais}`

**Clima** (13): `tmax_mean`, `tmin_mean`, `tmed_mean`, `pr_sum`, `rh_mean`, `eto_sum`, `rs_mean`, `n_dias`, `n_dias_tmax`, `n_dias_pr` + lags de 6 variáveis × 4 = 24 cols

**População/PIB/Socio** (6): `populacao_total`, `pib_mil_reais`, `idhm`, `gini`, `area_km2`, `densidade_hab_km2`

**Territorial** (7): `nome_municipio`, `uf_nome`, `regiao_nome`, `cod_mesorregiao`, `nome_mesorregiao`, `cod_microrregiao`, `nome_microrregiao`

**Derivadas** (2): `incidencia_100k`, `pib_per_capita`

## 🎯 Próximos passos (em ordem de prioridade)

### ✅ Concluído
- [x] Todos os 4 datasets
- [x] Merge final
- [x] Validação epidemiológica

### ⬜ Opções pendentes

**A) Atualizar PIB 2022-2023** (15 min)
- IBGE divulgou em 19/12/2025
- FTP: `https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/xlsx/`
- API SIDRA pode estar bloqueada por Cloudflare — usar FTP

**B) Análise exploratória + figuras para artigo** (1-2h)
- Série temporal nacional 2000-2025 (destaque 2024)
- Sazonalidade por região (5 curvas)
- Heatmap incidência UF × ano
- Correlação lag × casos (heatmap)
- Mapa municipal da incidência

**C) Modelagem estatística** (3-5h)
- Regressão Poisson/NegBin com efeitos fixos municipais
- Modelos com lags climáticos
- Quantificar contribuição relativa (clima vs socio vs histórico)

**D) Calcular ETO via Hargreaves** para 2021-2025 (30 min, opcional)

**Recomendação**: **A → B → C** — atualizar PIB é rápido, figuras materializam resultados, modelagem vem depois.

## 🐍 Scripts-chave (principais)

| Script | Função |
|---|---|
| `reconstruir_sinan_v3.py` | Reconstrói SINAN agregado (parser duplo sem_not + classificação por período) |
| `merge_final.py` | Gera base analítica final |
| `agregar_clima_semanal_v2.py` | Agrega clima em semanas CDC |
| `unificar_clima.py` | Junta BR-DWGD + NASA (original + retry) |
| `validacao_v3.py` | Valida série temporal, região, lags |
| `corrigir_pr_faltante_v3_geografico.py` | Imputação por vizinho haversine |
| `baixar_nasa_power.py` | Primeira tentativa NASA (rate limit falhou) |
| `retry_nasa_power.py` | Retry com rate limiting correto (4 workers × 8s) |

## ⚠️ Gotchas para próximas sessões

1. **Nunca use `pd.concat` em 26M registros** — usar `pyarrow.parquet.ParquetWriter` em chunks
2. **Nunca use `.zfill(7)` cegamente em `cod_mun`** — verificar se é 6 ou 7 dígitos
3. **`sum()` no pandas retorna 0 quando tudo é NaN** — usar `min_count=1`
4. **Windows PowerShell** redireciona `stderr` como `RemoteException` — normal, não é erro do Python
5. **`arrow` faz memory-map no Windows** — nunca escrever no mesmo arquivo que está lendo
6. **`brclimr` retorna `pr` 100% NaN em ~32 municípios** — sempre verificar antes de agregar
7. **NASA POWER limita ~30 req/min por IP** — usar 4 workers × 8s sleep, com retry
8. **`pd.array(float_com_NaN, dtype="Int32")` falha** — usar `pd.array(pd.to_numeric(...), dtype="Int32")`

## 📈 Achados-chave para o artigo

1. **2024: maior epidemia da história** — 6M casos, 2.829/100k, explosão em todas as regiões
2. **Expansão geográfica para o Sul** — incidência subiu de 1.059 (2023) para 3.725 (2024)
3. **Gradiente regional consistente** — CO > SE > S > N > NE
4. **Sazonalidade distinta por região** — N (fev) → CO (mar) → S/SE (abr) → NE (mai)
5. **Clima com lag de 4 semanas é determinante** — `pr_sum_lag4` r = +0,47 (agregado nacional)

## 📌 Status final

**Base analítica pronta e validada** — pronta para análise exploratória, figuras e modelagem. Nenhum bug conhecido pendente. Todas as decisões metodológicas documentadas. Próxima sessão pode continuar em **A**, **B** ou **C** sem retrabalho.