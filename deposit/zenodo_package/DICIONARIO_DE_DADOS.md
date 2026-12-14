
**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.0
**Data**: 10 de novembro de 2026
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Documento complementar**: [docs/project/00 - ESTADO ATUAL DO DATASET.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/00%20-%20ESTADO%20ATUAL%20DO%20DATASET.md) (visão executiva), [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md) (justificativas)

---

## 1. Como usar este dicionário

Este documento descreve cada uma das 80 colunas da base analítica. As colunas estão agrupadas por função (identificação, casos, clima, socioambiental, territorial, derivadas, flags). Para cada coluna, são listados:

- **Tipo**: tipo de dado no Parquet
- **Unidade**: unidade de medida
- **Cobertura**: percentual preenchido e anos com NaN
- **Fonte**: arquivo ou dataset de origem
- **Definição**: significado preciso
- **Notas**: limitações, cuidados de uso ou decisões metodológicas

Convenções usadas neste documento:
- `NaN` significa valor ausente (não zero)
- `NULL` é usado como sinônimo de `NaN` quando descreve ausência de fonte
- Percentuais de cobertura são calculados sobre as 7.604.415 linhas
- "Anos com NaN" listam apenas anos inteiros com ausência, não lacunas pontuais

---

## 2. Grupo 1 — Identificação (5 colunas)

### 2.1 `cod_mun`

| Atributo | Valor |
|---|---|
| Tipo | string (7 caracteres) |
| Unidade | código IBGE |
| Cobertura | 100% |
| Fonte | IBGE, harmonizado a partir do SINAN e demais fontes |
| Definição | Código IBGE de 7 dígitos do município (formato UFMMMMD, onde D é o dígito verificador) |
| Notas | Todos os 5.571 municípios têm 7 dígitos. O código de 6 dígitos do SINAN bruto foi corrigido por mapa construído a partir da lista oficial do IBGE (não por `.zfill(7)`, que produziria códigos inválidos). |

### 2.2 `ano_epi`

| Atributo | Valor |
|---|---|
| Tipo | int32 |
| Unidade | ano epidemiológico CDC |
| Cobertura | 100% |
| Fonte | calculado a partir da data |
| Definição | Ano da semana epidemiológica CDC/MMWR. Para datas de transição (ex: 2023-12-31), pode diferir do ano civil. |
| Notas | Cobre 1999 (apenas W52, transição), 2000 a 2025 (completos), 2026 (apenas W01, transição). As semanas 1999-W52 e 2026-W01 são transições normais do calendário CDC. |

### 2.3 `sem_epi`

| Atributo | Valor |
|---|---|
| Tipo | int32 |
| Unidade | semana epidemiológica CDC (1 a 53) |
| Cobertura | 100% |
| Fonte | calculado a partir da data |
| Definição | Semana epidemiológica CDC/MMWR. Semana vai de domingo a sábado, e a semana 1 é a que contém a primeira quinta-feira do ano. |
| Notas | Anos com 53 semanas no período sob CDC: ex. 2000, 2004, 2020 (lista completa depende do calendário). Células 2023-W53 e 2025-W53 **constam na base como placeholders** mas **não** existem no CDC standard — não reivindicar 2025-W53 como semana válida (D-07; ver [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md)). |

### 2.4 `uf_sigla`

| Atributo | Valor |
|---|---|
| Tipo | string (2 caracteres) |
| Unidade | sigla de UF |
| Cobertura | 100% |
| Fonte | IBGE |
| Definição | Sigla da Unidade da Federação (ex: SP, RJ, MG) |
| Notas | 27 UFs (26 estados + DF) |

### 2.5 `regiao_sigla`

| Atributo | Valor |
|---|---|
| Tipo | string (2 caracteres) |
| Unidade | sigla de região |
| Cobertura | 100% |
| Fonte | IBGE |
| Definição | Sigla da macrorregião (CO, SE, S, N, NE) |
| Notas | 5 regiões |

---

## 3. Grupo 2 — SINAN (19 colunas)

Todas as colunas deste grupo têm cobertura 100% e são preenchidas com 0 quando não há registro no SINAN para a semana. Isso preserva a interpretação epidemiológica (semana sem notificação = zero casos).

### 3.1 Contagens gerais

**`casos_notificados`** (int64, contagem)
Total de notificações no SINAN para o município e semana. Inclui confirmados, descartados e ignorados. Fonte: SINAN/DATASUS.

**`casos_confirmados`** (int64, contagem)
Notificações com classificação final confirmada. Critério de classificação: códigos 1-4 para 2000-2013, códigos 10-13 para 2014-2025 (mudança de esquema em 2014, ver [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md)). Fonte: SINAN/DATASUS.

**`casos_descartados`** (int64, contagem)
Notificações com classificação final descartada (código 5 em todos os períodos). Fonte: SINAN/DATASUS.

**`obitos_dengue`** (int64, contagem)
Óbitos cuja evolução foi registrada como óbito por dengue. Fonte: SINAN/DATASUS.

**`obitos_outras`** (int64, contagem)
Óbitos cuja evolução foi registrada como óbito por outras causas. Fonte: SINAN/DATASUS.

**`hospitalizados`** (int64, contagem)
Notificações com hospitalização registrada como Sim. Fonte: SINAN/DATASUS.

### 3.2 Distribuição por sexo

**`casos_sexo_fem`** (int64, contagem)
Casos notificados com sexo Feminino. Fonte: SINAN/DATASUS.

**`casos_sexo_mas`** (int64, contagem)
Casos notificados com sexo Masculino. Fonte: SINAN/DATASUS.

**`casos_sexo_ign`** (int64, contagem)
Casos notificados com sexo Ignorado. Fonte: SINAN/DATASUS.

### 3.3 Distribuição por faixa etária

Todas as colunas são do tipo int64, contagem, com cobertura 100%. Definição: casos notificados na faixa etária correspondente. Fonte: SINAN/DATASUS. As faixas são compatíveis com as projeções populacionais do IBGE.

| Coluna | Faixa etária |
|---|---|
| `casos_idade_menor1` | Menor de 1 ano |
| `casos_idade_1_4` | 1 a 4 anos |
| `casos_idade_5_9` | 5 a 9 anos |
| `casos_idade_10_14` | 10 a 14 anos |
| `casos_idade_15_19` | 15 a 19 anos |
| `casos_idade_20_29` | 20 a 29 anos |
| `casos_idade_30_39` | 30 a 39 anos |
| `casos_idade_40_49` | 40 a 49 anos |
| `casos_idade_50_59` | 50 a 59 anos |
| `casos_idade_60_69` | 60 a 69 anos |
| `casos_idade_70_79` | 70 a 79 anos |
| `casos_idade_80mais` | 80 anos ou mais |

---

## 4. Grupo 3 — Clima (13 colunas diretas)

Este grupo cobre seis variáveis climáticas, cada uma com uma coluna de valores e colunas auxiliares de qualidade.

### 4.1 Temperatura

**`tmax_mean`** (float64, °C)
Temperatura máxima média da semana. Cobertura: 99,12% (66.921 NaN). Fonte: BR-DWGD 2000-W01 a 2020-W31; BR-DWGD Zenodo 2020-W32 a 2024-W11; NASA POWER 2024-W12 a 2026-W01 e 8 municípios sem BR-DWGD. Definição: média espacial do máximo diário, agregada por média semanal.

**`tmin_mean`** (float64, °C)
Temperatura mínima média da semana. Cobertura: 99,12% (66.921 NaN). Fonte: mesma de `tmax_mean`. Definição: média espacial do mínimo diário, agregada por média semanal.

**`tmed_mean`** (float64, °C)
Temperatura média da semana, calculada como `(tmax_mean + tmin_mean) / 2`. Cobertura: herda de `tmax_mean` e `tmin_mean`. Fonte: derivada.

### 4.2 Precipitação

**`pr_sum`** (float64, mm/semana)
Precipitação acumulada da semana. Cobertura: 99,49% (38.997 NaN). Fonte: mesma de `tmax_mean`. Definição: soma semanal da precipitação média diária.

**Nota**: a coluna `pr_sum` do BR-DWGD Zenodo foi obtida somando `pr_3.2.3_mean` (média espacial da precipitação diária) ao longo dos 7 dias da semana CDC. A estatística `pr_3.2.3_sum` do Parquet original não foi usada porque representa a soma sobre os pixels (unidade mm·pixel/dia), não a precipitação semanal.

### 4.3 Umidade relativa

**`rh_mean`** (float64, %)
Umidade relativa média da semana. Cobertura: 99,12% (66.921 NaN). Fonte: mesma de `tmax_mean`. Definição: média espacial da umidade diária, agregada por média semanal.

### 4.4 Radiação solar

**`rs_mean`** (float64, MJ/m²/dia)
Radiação solar média da semana. Cobertura: 99,12% (66.921 NaN). Fonte: mesma de `tmax_mean`. Definição: média espacial da radiação diária, agregada por média semanal.

### 4.5 Evapotranspiração

**`eto_sum`** (float64, mm/semana)
Evapotranspiração de referência acumulada da semana. Cobertura: 99,23% (58.347 NaN). Fonte: BR-DWGD original 2000-W01 a 2020-W31; BR-DWGD Zenodo 2020-W32 a 2024-W11; Hargreaves calibrado 2024-W12 a 2026-W01 (e 8 municípios no gap BR-DWGD). Definição: soma semanal da evapotranspiração diária.

**Nota**: para 2024-W12 a 2026-W01, `eto_sum` é estimada por Hargreaves calibrado (`ETo_corrigido = -1,8651 + 0,9077 × ETo_hargreaves`), com R² de 0,80 (in-sample) e 0,82 (out-of-sample 2023-2024). A calibração foi ajustada contra BR-DWGD no período de sobreposição 2020-W32 a 2024-W11 (n=1.051.407). Ver [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md) para detalhes.

### 4.6 Colunas auxiliares de qualidade

**`n_dias`** (int64, contagem)
Número de dias com dados válidos na semana. Valor esperado: 7 para semanas completas.

**`n_dias_tmax`** (int64, contagem)
Número de dias com `tmax_mean` válido na semana.

**`n_dias_pr`** (int64, contagem)
Número de dias com `pr_sum` válido na semana.

---

## 5. Grupo 4 — Clima (lags, 24 colunas)

Para cada uma das seis variáveis climáticas, são criados quatro lags (1 a 4 semanas). O lag N de uma variável X na semana T é o valor de X na semana T-N do mesmo município.

### 5.1 Lista de colunas

| Variável base | Lags |
|---|---|
| `tmax_mean` | `tmax_mean_lag1`, `tmax_mean_lag2`, `tmax_mean_lag3`, `tmax_mean_lag4` |
| `tmin_mean` | `tmin_mean_lag1`, `tmin_mean_lag2`, `tmin_mean_lag3`, `tmin_mean_lag4` |
| `tmed_mean` | `tmed_mean_lag1`, `tmed_mean_lag2`, `tmed_mean_lag3`, `tmed_mean_lag4` |
| `pr_sum` | `pr_sum_lag1`, `pr_sum_lag2`, `pr_sum_lag3`, `pr_sum_lag4` |
| `rh_mean` | `rh_mean_lag1`, `rh_mean_lag2`, `rh_mean_lag3`, `rh_mean_lag4` |
| `eto_sum` | `eto_sum_lag1`, `eto_sum_lag2`, `eto_sum_lag3`, `eto_sum_lag4` |

### 5.2 Definição e cálculo

Todas as colunas de lag são float64, com a mesma unidade da variável base, e cobertura herdada. Cálculo: `LAG(X, N) OVER (PARTITION BY cod_mun ORDER BY ano_epi, sem_epi)`. Os lags foram recalculados após cada merge que alterou variáveis climáticas (fase 2 e fase 2b).

**Justificativa**: o ciclo biológico do Aedes aegypti (aproximadamente 15 dias de ovo a adulto) somado ao período de incubação da dengue (4 a 7 dias) e ao atraso de notificação (aproximadamente 7 dias) implica que o efeito climático sobre os casos se manifesta com 2 a 6 semanas de defasagem. Os lags de 1 a 4 semanas capturam essa janela.

**Nota sobre as primeiras semanas de cada município**: nas primeiras 4 semanas de cada município na base, os lags são `NaN` (não há semanas anteriores).

---

## 6. Grupo 5 — População, PIB e Socioambiental (6 colunas)

### 6.1 População

**`populacao_total`** (float64, habitantes)
População residente total do município no ano epidemiológico. Cobertura: 99,84% (12.452 NaN). Fonte: IBGE/POPSVS do DATASUS, com harmonização interna dos censos de 2000, 2010, 2022, contagem de 2007 e estimativas anuais. Definição: população residente no ano de referência.

**Notas**:
- A base do DATASUS/POPSVS foi escolhida por ser o padrão adotado pelo Ministério da Saúde para cálculo de indicadores epidemiológicos.
- Valores de referência: 2010 (194.749.329), 2022 (210.862.983), 2024 (212.583.750), 2025 (213.421.037).
- Os 12.452 NaN são as semanas 1999-W52 e 2026-W01 (transições), sem população por não pertencerem ao período nominal.

### 6.2 PIB

**`pib_mil_reais`** (float64, milhares de reais)
Produto Interno Bruto municipal a preços correntes. Cobertura: 84,33% (1.191.654 NaN). Fonte: SIDRA tabela 5938 (2002 a 2021) e IBGE FTP (2022 e 2023).

**Notas**:
- Anos com cobertura 100%: 2002 a 2023 (exceto Guamare/RN 2012).
- Anos com NaN integral: 2000, 2001 (antes do início da série SIDRA), 2024, 2025 (IBGE postergou para 2027).
- Guamare/RN 2012 tem PIB de -19.046 milhares de reais (valor oficial do IBGE, refletindo ajuste contábil de royalties petrolíferos).
- 11 municípios têm PIB intermitente (não publicado em alguns anos).

### 6.3 IDHM

**`idhm`** (float64, índice de 0 a 1)
Índice de Desenvolvimento Humano Municipal. Cobertura: 99,73% (20.683 NaN). Fonte: Atlas do Desenvolvimento Humano (Ipeadata), valores de 1991, 2000 e 2010.

**Notas**:
- Anos com valor real observado: 1991, 2000, 2010.
- Anos com forward-fill do valor de 2010: 2011 a 2025.
- A série PNAD do IDHM (2012-2024) não tem desagregação municipal (apenas Brasil, regiões e UFs). O forward-fill é a única opção disponível com dado oficial.
- Os 20.683 NaN são municípios criados após 2010, que não constam no Atlas.

### 6.4 Gini

**`gini`** (float64, índice de 0 a 1)
Índice de Gini da renda domiciliar per capita. Cobertura: 99,73% (20.683 NaN). Fonte: Atlas do Desenvolvimento Humano (Ipeadata), valores de 1991, 2000 e 2010.

**Notas**: mesmas notas de `idhm` (forward-fill pós-2010, limitação inerente à fonte).

### 6.5 Área territorial

**`area_km2`** (float64, km²)
Área territorial do município. Cobertura: 100%. Fonte: SIDRA tabela 1301 (variável 615, ano 2010). Definição: área territorial do município em 2010.

**Nota**: a área é mantida constante no período (variação desprezível no período 2000-2025).

### 6.6 Densidade demográfica

**`densidade_hab_km2`** (float64, hab/km²)
Densidade demográfica do município no ano epidemiológico, calculada como `populacao_total / area_km2`. Cobertura: 99,84% (herda NaN de `populacao_total`). Fonte: derivada.

---

## 7. Grupo 6 — Territorial (7 colunas)

Todas as colunas deste grupo são string, cobertura 100%, e vêm da API de localidades do IBGE.

**`nome_municipio`**: nome oficial do município.

**`uf_nome`**: nome por extenso da Unidade da Federação.

**`regiao_nome`**: nome por extenso da macrorregião (Centro-Oeste, Sudeste, Sul, Norte, Nordeste).

**`cod_mesorregiao`**: código IBGE da mesorregião.

**`nome_mesorregiao`**: nome da mesorregião.

**`cod_microrregiao`**: código IBGE da microrregião.

**`nome_microrregiao`**: nome da microrregião.

---

## 8. Grupo 7 — Derivadas (2 colunas)

### 8.1 `incidencia_100k`

| Atributo | Valor |
|---|---|
| Tipo | float64 |
| Unidade | casos por 100 mil habitantes |
| Cobertura | 99,84% (NaN quando `populacao_total` é NULL ou 0) |
| Fonte | derivada |
| Definição | `casos_confirmados / populacao_total × 100.000` |

**Notas**:
- Usa `casos_confirmados`, não `casos_notificados`. A escolha segue a prática epidemiológica padrão.
- Pode ser `NaN` em semanas com `populacao_total = 0` ou NULL (1999-W52, 2026-W01).
- É a métrica principal para análise de incidência.

### 8.2 `pib_per_capita`

| Atributo | Valor |
|---|---|
| Tipo | float64 |
| Unidade | reais por habitante |
| Cobertura | 84,33% (herda NaN de `pib_mil_reais` e `populacao_total`) |
| Fonte | derivada |
| Definição | `pib_mil_reais × 1.000 / populacao_total` |

**Notas**:
- O multiplicador 1.000 converte milhares de reais para reais.
- Pode ser negativo para Guamare/RN 2012 (herda o PIB oficial negativo).
- Anos com NaN: mesmos de `pib_mil_reais` (2000-2001, 2024-2025, Guamare/RN 2012).

---

## 9. Grupo 8 — Flags (5 colunas)

As flags foram adicionadas nas fases 2, 3 e 2b para dar rastreabilidade sobre a origem de cada valor. São todas string (ou boolean, no caso de `is_transition_week`), cobertura 100%.

### 9.1 `clima_source`

| Atributo | Valor |
|---|---|
| Tipo | string |
| Valores possíveis | `brdwgd_original`, `brdwgd_zenodo`, `nasa_power` |
| Definição | Fonte das variáveis climáticas (Tmax, Tmin, Tmed, pr, RH, Rs) na célula |

**Distribuição**:

| Valor | Linhas | Período |
|---|---|---|
| `brdwgd_original` | 6.016.680 | 2000-W01 a 2020-W31 |
| `brdwgd_zenodo` | 1.051.407 | 2020-W32 a 2024-W11 |
| `nasa_power` | 536.328 | 2024-W12 a 2026-W01 e 8 municípios sem BR-DWGD |

**Nota**: a flag é baseada em `pr_sum` (valor real), não no join. Isso garante que células com BR-DWGD mas `pr_sum = NULL` sejam corretamente classificadas como `nasa_power` (fallback), não como `brdwgd_zenodo`.

### 9.2 `eto_source`

| Atributo | Valor |
|---|---|
| Tipo | string |
| Valores possíveis | `brdwgd_original`, `brdwgd_zenodo`, `hargreaves_calibrado`, `missing_2024_2025`, `missing_brdwgd_gap` |
| Definição | Fonte de `eto_sum` na célula |

**Distribuição**:

| Valor | Linhas | Período | Cobertura de `eto_sum` |
|---|---|---|---|
| `brdwgd_original` | 6.016.680 | 2000-W01 a 2020-W31 | 99,2% (0,8% NaN herdado) |
| `brdwgd_zenodo` | 1.051.407 | 2020-W32 a 2024-W11 | 100% |
| `hargreaves_calibrado` | 525.186 | 2024-W12 a 2026-W01 + 8 muns no gap | 100% |
| `missing_2024_2025` | 5.571 | placeholder 2025-W53 (CDC standard: inexistente; D-07) | 0% |
| `missing_brdwgd_gap` | 5.571 | 2023-W53 (CDC inexistente) | 0% |

**Notas**:
- A distinção entre `missing_2024_2025` e `missing_brdwgd_gap` é operacional: a primeira será preenchida se Hargreaves for recalculado em versões futuras; a segunda é estrutural (semana CDC inexistente).
- Os 8 municípios que receberam Hargreaves no gap BR-DWGD são: 1504752, 4212650, 4220000, 4314548, 5006275, 5101837 (criados após 2010) mais 4202453 (Bombinhas/SC) e 2605459 (Fernando de Noronha/PE).

### 9.3 `sinan_status`

| Atributo | Valor |
|---|---|
| Tipo | string |
| Valores possíveis | `consolidated`, `provisional`, NULL |
| Definição | Status de consolidação dos dados do SINAN |

**Distribuição**:

| Valor | Linhas | Período |
|---|---|---|
| `consolidated` | 7.589.763 | 2000 a 2024 |
| `provisional` | 295.263 | 2025 |
| NULL | 12.452 | 1999-W52 e 2026-W01 |

**Notas**:
- Dados de 2025 são `provisional` porque o SINAN tem atraso de notificação e consolidação. Análises de tendência devem truncar em 2024 ou tratar 2025 como parcial.
- Anos de transição CDC (1999-W52, 2026-W01) ficam NULL porque não pertencem a nenhum ano epidemiológico nominal.

### 9.4 `is_transition_week`

| Atributo | Valor |
|---|---|
| Tipo | boolean |
| Valores possíveis | `true`, `false` |
| Definição | Indica se a linha é uma semana de transição CDC (1999-W52 ou 2026-W01) |

**Distribuição**:

| Valor | Linhas |
|---|---|
| `true` | 11.142 |
| `false` | 7.593.273 |

**Notas**:
- As semanas de transição têm `populacao_total = NULL`, `incidencia_100k = NULL`, e clima limitado.
- São mantidas na base para preservar a integridade da série temporal contínua, mas não devem ser usadas em análises de incidência.

### 9.5 `pib_source`

| Atributo | Valor |
|---|---|
| Tipo | string |
| Valores possíveis | `sidra_5938`, `ibge_2022_2023`, NULL |
| Definição | Fonte de `pib_mil_reais` na célula |

**Distribuição**:

| Valor | Linhas | Período |
|---|---|---|
| `sidra_5938` | 5.827.911 | 2002 a 2021 |
| `ibge_2022_2023` | 584.850 | 2022 e 2023 |
| NULL | 1.191.654 | 2000-2001, 2024-2025, Guamare/RN 2012 |

**Notas**:
- `sidra_5938` corresponde à tabela 5938 do SIDRA (PIB a preços correntes, variável 37).
- `ibge_2022_2023` corresponde à base de dados 2010-2023 do FTP do IBGE, publicada em 19/12/2025.
- PIB 2000-2001 e 2024-2025 não têm fonte oficial (a série SIDRA começa em 2002, e o IBGE postergou a publicação de 2024-2025 para 2027).

---

## 10. Tabela de cobertura consolidada

| Variável | Cobertura | Anos com NaN integral | Observação |
|---|---|---|---|
| `cod_mun` | 100% | nenhum | 7 dígitos |
| `ano_epi` | 100% | nenhum | |
| `sem_epi` | 100% | nenhum | |
| `uf_sigla` | 100% | nenhum | |
| `regiao_sigla` | 100% | nenhum | |
| `casos_notificados` | 100% | nenhum | 0 quando sem registro |
| `casos_confirmados` | 100% | nenhum | 0 quando sem registro |
| `casos_descartados` | 100% | nenhum | 0 quando sem registro |
| `obitos_dengue` | 100% | nenhum | 0 quando sem registro |
| `obitos_outras` | 100% | nenhum | 0 quando sem registro |
| `hospitalizados` | 100% | nenhum | 0 quando sem registro |
| `casos_sexo_*` | 100% | nenhum | 0 quando sem registro |
| `casos_idade_*` | 100% | nenhum | 0 quando sem registro |
| `tmax_mean` | 99,12% | nenhum | 8 muns + 2023/2025-W53 |
| `tmin_mean` | 99,12% | nenhum | idem |
| `tmed_mean` | 99,12% | nenhum | derivada |
| `pr_sum` | 99,49% | nenhum | idem |
| `rh_mean` | 99,12% | nenhum | idem |
| `rs_mean` | 99,12% | nenhum | idem |
| `eto_sum` | 99,23% | 2024, 2025 (parcial) | Hargreaves calibrado |
| `n_dias` | 99,50% | nenhum | |
| `n_dias_tmax` | 99,12% | nenhum | |
| `n_dias_pr` | 99,49% | nenhum | |
| Lags (24) | herdam | herdam | primeiras 4 semanas de cada mun |
| `populacao_total` | 99,84% | nenhum | 12.452 transições |
| `pib_mil_reais` | 84,33% | 2000, 2001, 2024, 2025 | |
| `idhm` | 99,73% | nenhum | forward-fill pós-2010 |
| `gini` | 99,73% | nenhum | forward-fill pós-2010 |
| `area_km2` | 100% | nenhum | 2010 |
| `densidade_hab_km2` | 99,84% | nenhum | derivada |
| `nome_municipio` | 100% | nenhum | |
| `uf_nome` | 100% | nenhum | |
| `regiao_nome` | 100% | nenhum | |
| `cod_mesorregiao` | 100% | nenhum | |
| `nome_mesorregiao` | 100% | nenhum | |
| `cod_microrregiao` | 100% | nenhum | |
| `nome_microrregiao` | 100% | nenhum | |
| `incidencia_100k` | 99,84% | nenhum | herda de pop |
| `pib_per_capita` | 84,33% | herda de PIB | |
| `clima_source` | 100% | nenhum | flag |
| `eto_source` | 100% | nenhum | flag |
| `sinan_status` | 100% | nenhum | flag |
| `is_transition_week` | 100% | nenhum | flag |
| `pib_source` | 100% | nenhum | flag |

---

## 11. Notas sobre imputação e valores derivados

### 11.1 Colunas com imputação

Apenas duas colunas têm valores imputados:

**`pr_sum`** para 32 municípios no BR-DWGD original: a precipitação foi imputada por vizinho geográfico mais próximo via distância haversine, restrita à mesma UF. Mediana da distância: 15,4 km. IQR: 9,2 a 41,2 km. Exceção: Fernando de Noronha (2605459), imputado de município a 496 km, único caso crítico. Documentado em `mapa_imputacao_pr.csv`.

**`eto_sum`** para 2024-W12 a 2026-W01: Hargreaves calibrado contra BR-DWGD no período de sobreposição. Coeficientes: `a = -1,8651`, `b = 0,9077`. R² de 0,80 (in-sample) e 0,82 (out-of-sample). Documentado em [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md).

### 11.2 Colunas com forward-fill

Duas colunas têm forward-fill:

**`idhm`** e **`gini`**: valores de 2010 mantidos para 2011 a 2025. Motivo: série PNAD do IDHM/Gini não tem desagregação municipal; o Atlas só publica 1991, 2000 e 2010. Recomendação do Ipea/PNUD é não imputar. Documentado em [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md).

### 11.3 Colunas derivadas

**`tmed_mean`**: `(tmax_mean + tmin_mean) / 2`. Não é uma média de três temperaturas diárias (Tmax, Tmin, Tmed observadas); é uma aproximação a partir de Tmax e Tmin.

**`densidade_hab_km2`**: `populacao_total / area_km2`.

**`incidencia_100k`**: `casos_confirmados / populacao_total × 100.000`.

**`pib_per_capita`**: `pib_mil_reais × 1.000 / populacao_total`.

**Lags**: `LAG(variável, N) OVER (PARTITION BY cod_mun ORDER BY ano_epi, sem_epi)`.

---

## 12. Cuidados de uso

### 12.1 Interpretação de `casos_confirmados`

A coluna reflete casos notificados e confirmados no SINAN. Estudos apontam subnotificação de 30-70% em algumas regiões, especialmente Norte e Nordeste. Análises de incidência absoluta devem ser interpretadas como incidência de casos notificados, não de casos reais.

### 12.2 Interpretação de `eto_sum` 2024-2025

`eto_sum` para 2024-W12 a 2026-W01 é estimada por Hargreaves calibrado. A calibração remove o viés sistemático médio (bias residual de 0%), mas o método não captura a influência de umidade e vento. Resíduo por região: S (R²=0,91), SE (0,84), CO (0,66), NE (0,63), N (0,28). Análises restritas à região Norte devem ser interpretadas com cautela.

### 12.3 Interpretação de `idhm` e `gini` pós-2010

Os valores de 2011 a 2025 são iguais aos de 2010. Análises que dependem de variação temporal de IDHM/Gini devem restringir-se a 1991, 2000 e 2010, ou usar as versões paralelas `_real` (sem forward-fill).

### 12.4 Interpretação de `pib_mil_reais` 2022-2023

Os valores de 2022-2023 vêm da base de dados do IBGE publicada em 19/12/2025. A edição 2022-2023 não inclui a abertura setorial (agro/indústria/serviços), apenas PIB total e PIB per capita. A série 2022-2023 é compatível com a série SIDRA **2002–2021** (cobertura da tabela 5938); a validação cruzada FTP×SIDRA usa a janela sobreposta **2010–2021** (D-05 closed).

### 12.5 Interpretação de `sinan_status`

Dados de 2025 são `provisional`. Análises de tendência devem truncar em 2024 ou tratar 2025 como parcial. A flag permite filtrar facilmente (`WHERE sinan_status = 'consolidated'`).

### 12.6 Interpretação de `is_transition_week`

Semanas 1999-W52 e 2026-W01 não têm população e têm clima limitado. Análises de incidência devem filtrar (`WHERE is_transition_week = FALSE`).

### 12.7 Interpretação de `pib_source`

A flag permite separar 2022-2023 (fonte `ibge_2022_2023`) de 2002-2021 (fonte `sidra_5938`) em análises que exijam consistência de fonte.

---

## 13. Notas de versão

| Versão | Data | Mudanças |
|---|---|---|
| 1.0.1 | 07/12/2026 | D-05/D-07: SIDRA cobertura vs overlap; placeholders W53 sem reivindicar 2025-W53 CDC. |
| 1.0 | 10/11/2026 | Documento inicial, cobrindo as 80 colunas da base |

Este documento deve ser atualizado quando:
- Uma coluna for adicionada ou removida
- Uma definição de coluna for alterada
- Uma nova fonte de dados for integrada
- Um novo método de imputação for aplicado
- A cobertura de alguma variável mudar

Para contexto sobre o estado geral da base, consultar [docs/project/00 - ESTADO ATUAL DO DATASET.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/00%20-%20ESTADO%20ATUAL%20DO%20DATASET.md). Para justificativas metodológicas, consultar [docs/project/02 - DECISÕES E LIMITAÇÕES.md](https://github.com/rochelAsc/Dengue-dataset-environment/blob/main/docs/project/02%20-%20DECIS%C3%95ES%20E%20LIMITA%C3%87%C3%95ES.md).