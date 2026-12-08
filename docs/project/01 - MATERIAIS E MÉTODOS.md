
**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.0
**Data**: 10 de novembro de 2026
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Documento complementar**: [[00 - ESTADO ATUAL DO DATASET]] (visão executiva), [[02 - DECISÕES E LIMITAÇÕES]] (justificativas), [[03 - REPRODUTIBILIDADE]] (guia operacional), [[04 - DICIONÁRIO DE DADOS]] (descrição das colunas)

---

## 1. Como usar este documento

Este documento é a seção "Materiais e Métodos" do artigo, pronta para submissão. Foi escrito para ser autocontido, no formato que revisores de periódicos epidemiológicos esperam, com todos os números desta base.

O texto está organizado em seções numeradas que correspondem à estrutura típica de um artigo empírico em epidemiologia: desenho do estudo, fontes de dados, harmonização, agregação, integração, clima, controle de qualidade, limitações e reprodutibilidade. Cada seção pode ser lida independentemente, mas o conjunto forma um argumento coeso sobre a validade do dataset.

Convenções:
- Números entre parênteses remetem à seção correspondente deste documento.
- Referências metodológicas estão ao final (seção 10).
- As decisões e limitações detalhadas estão em [[02 - DECISÕES E LIMITAÇÕES]].
- A descrição de cada coluna está em [[04 - DICIONÁRIO DE DADOS]].

---

## 2. Desenho do estudo

Estudo ecológico de série temporal, com granularidade município × semana epidemiológica, cobrindo os 5.571 municípios brasileiros no período de 2000-W01 a 2025-W52. A unidade de análise é o par (município, semana CDC/MMWR). O desfecho principal é o número de casos confirmados de dengue por 100 mil habitantes. As exposições de interesse são variáveis climáticas (temperatura máxima, mínima e média, precipitação, umidade relativa, radiação solar, evapotranspiração de referência) com lags de 1 a 4 semanas, e variáveis socioambientais (PIB per capita, IDHM, Gini, densidade demográfica).

A escolha da granularidade município × semana se justifica por três razões. Primeiro, é a granularidade máxima disponível para o SINAN sem perda de poder estatístico. Segundo, captura a dinâmica sazonal da dengue, que é o padrão temporal dominante. Terceiro, permite efeitos fixos municipais em modelos de painel, controlando por características não observadas invariantes no tempo.

---

## 3. Fontes de dados

### 3.1 SINAN (casos)

Os dados de casos vêm dos microdados brutos do Sistema de Informação de Agravos de Notificação (SINAN), disponibilizados pelo DATASUS no FTP (`ftp.datasus.gov.br/dissemin/publicos/SINAN/DADOS/FINAIS/`). Foram utilizados 26 arquivos (`DENGBR00.dbc` a `DENGBR25.dbc`), totalizando 26.534.225 registros brutos, dos quais 26.525.976 (99,97%) foram considerados válidos após harmonização.

O SINAN é a única fonte nacional individualizada de notificações de dengue, com variáveis clínicas, laboratoriais, demográficas e de desfecho. Permite desagregação em qualquer nível geográfico (município, bairro, UF, região) e caracterização completa dos casos. A escolha pelos microdados brutos (em vez das tabulações agregadas do TabNet) preserva as variáveis individuais e permite agregações flexíveis.

### 3.2 IBGE (população)

As estimativas populacionais vêm do DATASUS/POPSVS (`ftp.datasus.gov.br/dissemin/publicos/IBGE/POPSVS/`), que harmoniza internamente os censos de 2000, 2010 e 2022, a contagem de 2007 e as estimativas anuais. Foram utilizados 26 arquivos (`POPSBR00.zip` a `POPSBR25.zip`), totalizando 23.461.002 registros, agregados para 144.821 (município × ano).

Essa base foi escolhida por ser o padrão adotado pelo Ministério da Saúde para cálculo de indicadores epidemiológicos, resolvendo o problema de lacunas nos anos censitários que afeta o uso direto das tabelas do SIDRA. Os totais nacionais batem com as estimativas oficiais do IBGE: 194.749.329 (2010), 210.862.983 (2022), 212.583.750 (2024), 213.421.037 (2025).

### 3.3 Clima (BR-DWGD + NASA POWER)

Os dados climáticos vêm de três fontes complementares:

**BR-DWGD original** (2000-W01 a 2020-W31): Brazilian Daily Weather Gridded Data, base oficial brasileira em grade diária com resolução de 0,1°, acessada via pacote R `brclimr`. Variáveis: `tmax`, `tmin`, `pr`, `rh`, `eto`, `rs`. Cobertura: 5.571 municípios.

**BR-DWGD Zenodo** (2020-W32 a 2024-W11): versão processada do BR-DWGD 3.2.3 com estatísticas zonais por município, depositada no Zenodo (registro 13906834, v2, publicado em 09/10/2024). Cobertura: 5.567 municípios (exclui 2 agregações estaduais e 2 municípios sem dados: Bombinhas/SC e Fernando de Noronha/PE).

**NASA POWER** (2024-W12 a 2026-W01 + 8 municípios sem BR-DWGD): reanálise global com resolução de ~50 km. Variáveis: `tmax`, `tmin`, `pr`, `rh`, `rs` (sem ETO, que é estimada por Hargreaves calibrado; ver 7).

A escolha combinada se justifica por três razões. Primeiro, o BR-DWGD é a base oficial brasileira e tem resolução espacial superior (~10 km vs ~50 km). Segundo, o BR-DWGD Zenodo estende a cobertura até 2024-03-20, reduzindo o gap de Hargreaves de 5,4 anos para 21 meses. Terceiro, o NASA POWER complementa o período 2024-W12 a 2026-W01 e os 8 municípios sem cobertura BR-DWGD.

A validação empírica do BR-DWGD contra o INMET (janeiro/2020) mostrou boa concordância: São Paulo (chuva calculada 260 mm vs INMET ~280 mm; Tmax 28,6°C vs ~29°C), Manaus (233 mm vs ~260 mm; 32,6°C vs ~32°C), Porto Alegre (95 mm vs ~110 mm; 31,4°C vs ~31°C). A qualidade do NASA POWER é documentada por Correia et al. (2024), com R² de 0,949 para precipitação mensal e 0,949 para temperatura mensal versus INMET.

### 3.4 Socioambiental

**IDHM e Gini**: séries `ADH_IDHM` e `ADH_GINI` do Ipeadata via API OData. Cobrem 1991, 2000 e 2010 (anos de Censo). Interpolação linear para todos os anos 2000-2025, com forward-fill após 2010 (ver 9.4).

**PIB municipal**: SIDRA tabela 5938 (variável 37 = PIB a preços correntes), 2002-2021. Para 2022-2023, base de dados 2010-2023 do FTP do IBGE (`base_de_dados_2010_2023_xlsx.zip`), publicada em 19/12/2025.

**Densidade demográfica**: população (já calculada) dividida por área territorial (SIDRA tabela 1301, variável 615, ano 2010).

**UF/Região**: API de localidades do IBGE (`servicodados.ibge.gov.br/api/v1/localidades/municipios`), incluindo mesorregião e microrregião.

---

## 4. Harmonização

### 4.1 Padronização geográfica (`cod_mun`)

A chave universal é o código IBGE de 7 dígitos (formato `UFMMMMD`, onde `D` é o dígito verificador). Os microdados brutos do SINAN trazem o código de 6 dígitos (sem DV) em parte dos registros. Aplicar `.zfill(7)` cegamente gera códigos inválidos (ex: `110001` → `0110001` em vez de `1100015`). A solução foi construir um mapa `6 → 7` a partir da lista oficial do IBGE: `mapa_6_para_7 = {c7[:6]: c7 for c7 in muns_oficiais}`.

Após a correção, 0 municípios inválidos.

### 4.2 Padronização temporal (semana epidemiológica)

O padrão adotado é o CDC/MMWR, também usado pelo SINAN no campo `SEM_NOT`. As regras são: semana vai de domingo a sábado; semana 1 é a que contém a primeira quinta-feira do ano; semanas podem chegar a 53 em alguns anos.

A implementação (`cdc_epiweek`) foi validada em datas de referência: 2000-01-01 (sáb) → 1999-W52; 2000-01-02 (dom) → 2000-W01; 2004-01-01 (qui) → 2004-W01; 2014-12-31 (qua) → 2015-W01; 2020-12-31 (qui) → 2020-W53. As semanas 52/1999 e 1/2026 na base são transições normais, não erros.

O campo `SEM_NOT` bruto do SINAN vem em três formatos misturados: `YYYYWW` (~90%, ex: `202410`), `WWYYYY` (~10%, 2000-2006, ex: `492000`), `YYWW` (<1%, ex: `0201`). O parser adotado detecta o formato por registro, verificando se os valores são válidos (ano entre 2000-2025, semana entre 1-53).

### 4.3 Classificação final de casos

Os códigos de classificação final mudaram em 2014. Para 2000-2006, o campo `CON_CLASSI` usa códigos 1-4 (confirmado) e 5 (descartado). Para 2007-2013, `CLASSI_FIN` usa os mesmos códigos 1-4 e 5. Para 2014-2025, `CLASSI_FIN` usa códigos 10-13 (confirmado) e 5 (descartado). Um parser que só reconhece 10-13 perde 5,7 milhões de casos de 2000-2013.

A função `classificar_por_periodo()` aplica o mapeamento correto conforme `ano_arquivo`. Resultado: 21.587.091 casos confirmados (antes 15,9 milhões).

### 4.4 Padronização demográfica

**Sexo**: `M/F` ou `1/2` → `Masculino/Feminino/Ignorado`.

**Raça/cor**: 1=Branca, 2=Preta, 3=Amarela, 4=Parda, 5=Indígena, 0/9=Ignorado.

**Idade**: conversão para anos completos. `NU_IDADE` (2000-2006) já em anos; `NU_IDADE_N` (2007+) codificado como `[unidade][valor]`, onde unidade é 1=horas, 2=dias, 3=meses, 4=anos.

**Faixas etárias**: `<1, 1-4, 5-9, 10-14, 15-19, 20-29, 30-39, 40-49, 50-59, 60-69, 70-79, 80+`, compatíveis entre SINAN e projeções populacionais.

### 4.5 Imputação de precipitação (32 municípios)

32 municípios tiveram `pr` 100% `NaN` no BR-DWGD (falha de extração regionalizada). A solução foi imputação pelo vizinho geográfico mais próximo via distância haversine, restrita à mesma UF. O código IBGE não serve como proxy de proximidade (é atribuído em ordem alfabética); a distância haversine garante proximidade climática real.

Estatísticas da imputação: mediana 15,4 km; IQR 9,2-41,2 km. Exceção: Fernando de Noronha (2605459), imputado de município a 496 km, único caso crítico. Impacto: 0,57% do total de registros, 0,002% da população. Documentado em `mapa_imputacao_pr.csv`.

---

## 5. Agregação

### 5.1 SINAN → município × semana

Entrada: 26.525.976 registros individuais. Saída: 1.323.461 linhas (município × ano_epi × semana_epi). Variáveis geradas: `casos_notificados`, `casos_confirmados`, `casos_descartados`, `obitos_dengue`, `obitos_outras`, `hospitalizados`, `casos_sexo_*`, `casos_idade_*`.

Cuidado importante: `sum(min_count=1)` em campos que podem ser todos `NaN`, para não confundir "sem dado" com "zero casos".

### 5.2 Clima → município × semana

Entrada: 52.907.787 registros diários. Saída: 7.565.418 linhas (município × semana). Agregações: média para `tmax`, `tmin`, `tmed`, `rh`, `rs`; soma para `pr` e `eto`. Contagens: `n_dias`, `n_dias_tmax`, `n_dias_pr`.

Lags: criados com `groupby("cod_mun").shift(n)` para n=1..4, para seis variáveis. Total: 24 colunas de lag. A justificativa é o ciclo biológico do Aedes aegypti (~15 dias ovo→adulto) somado ao período de incubação da dengue (~4-7 dias) e ao atraso de notificação (~7 dias), implicando que o efeito climático sobre os casos se manifesta com 2 a 6 semanas de defasagem. Os lags de 1 a 4 semanas capturam essa janela.

### 5.3 BR-DWGD Zenodo → município × semana

Entrada: 6 Parquets do Zenodo, cada um com 5-6 estatísticas por município-dia. Saída: 1.051.785 linhas (município × ano_epi × semana_epi), para 5.567 municípios e 189 semanas (2020-W32 a 2024-W11).

A estatística escolhida é `*_mean` (média espacial do indicador sobre os pixels do município), não `*_min`, `*_max`, `*_stdev`, `*_count` ou `*_sum`. A `_sum` (só para `pr`) é a soma sobre os pixels, unidade mm·pixel/dia, não precipitação semanal. A `_count` é o número de pixels válidos ponderado por área, não valor climático.

Agregação semanal: AVG para Tmax, Tmin, Tmed, RH, Rs; SUM para pr e ETo.

### 5.4 População, PIB e socioambiental → município × ano

População já em formato município × ano. PIB: 2002-2021 (SIDRA 5938) e 2022-2023 (IBGE FTP). IDHM/Gini: interpolação linear entre 1991, 2000 e 2010; forward-fill após 2010. Densidade: `populacao_total / area_km2`.

---

## 6. Integração (merge)

### 6.1 Construção da grade completa

Estratégia: `municípios × semanas_válidas` (produto cartesiano). Objetivo: garantir que semanas sem casos (zero) e semanas sem dados climáticos (NaN) sejam explicitamente representadas, em vez de omitidas (o que introduziria viés de seleção em modelos). Tamanho final: 5.571 municípios × 1.365 semanas = 7.604.415 linhas.

### 6.2 Sequência de left joins

A base é construída por left joins sucessivos:

```
base = grade_completa
base = base.merge(sinan_agg,   on=["cod_mun","ano_epi","sem_epi"])
base = base.merge(clima_sem,   on=["cod_mun","ano_epi","sem_epi"])
base = base.merge(populacao,   on=["cod_mun","ano_epi"])
base = base.merge(pib,         on=["cod_mun","ano_epi"])
base = base.merge(idhm_gini,   on=["cod_mun","ano_epi"])
base = base.merge(densidade,   on=["cod_mun","ano_epi"])
base = base.merge(uf_regiao,   on=["cod_mun"])
```

Preenchimento de casos ausentes: `casos_confirmados` etc. preenchidos com 0 quando não há registro no SINAN (semana sem notificação = zero casos), preservando a interpretação epidemiológica. Variáveis climáticas e socioambientais mantidas como NaN quando ausentes, para não confundir "sem dado" com "zero".

### 6.3 Substituição de NASA POWER por BR-DWGD Zenodo

Para o período 2020-W32 a 2024-W11, os valores do BR-DWGD Zenodo substituem o NASA POWER nos 5.567 municípios cobertos. Para os 8 municípios sem cobertura BR-DWGD (6 criados após 2010, mais Bombinhas/SC e Fernando de Noronha/PE), o NASA POWER é mantido.

O período de substituição (2020-W32 a 2024-W11) foi escolhido para incluir apenas semanas completas (7 dias), evitando semanas de transição. A fronteira 2024-W11 (2024-03-10 a 2024-03-16) é a última semana cheia coberta pelo BR-DWGD Zenodo.

### 6.4 Variáveis derivadas

**Incidência**: `incidencia_100k = casos_confirmados / populacao_total × 100.000`.

**PIB per capita**: `pib_per_capita = pib_mil_reais × 1000 / populacao_total`.

**Temperatura média**: `tmed_mean = (tmax_mean + tmin_mean) / 2`.

**Densidade**: `densidade_hab_km2 = populacao_total / area_km2`.

### 6.5 Flags de rastreabilidade

Foram adicionadas cinco flags:

- `clima_source`: fonte das variáveis climáticas (`brdwgd_original`, `brdwgd_zenodo`, `nasa_power`).
- `eto_source`: fonte de `eto_sum` (`brdwgd_original`, `brdwgd_zenodo`, `hargreaves_calibrado`, `missing_2024_2025`, `missing_brdwgd_gap`).
- `sinan_status`: status de consolidação (`consolidated` para 2000-2024, `provisional` para 2025, NULL para transições).
- `is_transition_week`: indica semanas de transição (1999-W52, 2026-W01).
- `pib_source`: fonte de `pib_mil_reais` (`sidra_5938`, `ibge_2022_2023`, NULL).

Essas flags permitem filtrar a base por fonte sem ambiguidade.

---

## 7. Evapotranspiração de referência (ETo): Hargreaves calibrado

O BR-DWGD não cobre 2024-W12 a 2026-W01 (21 meses). O NASA POWER não fornece ETo. Para preencher esse período, foi adotado o método de Hargreaves calibrado por regressão linear contra BR-DWGD no período de sobreposição (2020-W32 a 2024-W11).

### 7.1 Fórmula de Hargreaves

A fórmula de Hargreaves é:

```
ETo = 0,0023 × (Tmed + 17,8) × √(Tmax − Tmin) × (Ra / 2,45)
```

onde `ETo` é a evapotranspiração de referência (mm/dia), `Tmed`, `Tmax`, `Tmin` são temperaturas (°C), `Ra` é a radiação extraterrestre (MJ/m²/dia), e 2,45 é o calor latente de vaporização (MJ/kg).

`Ra` foi calculada a partir da latitude do município (`municipios_coords.csv`) e do dia do ano, pela fórmula padrão FAO-56. Para semanas CDC (7 dias), `Ra_semanal = Σ Ra_diário` (MJ/m²/semana).

### 7.2 Calibração afim

Hargreaves raw superestima ETo em clima úmido (viés de +17,65% no Brasil tropical), consistente com a literatura. A calibração afim ajusta:

```
ETo_corrigido = a + b × ETo_hargreaves_raw
```

com coeficientes `a = -1,8651` e `b = 0,9077`, obtidos por regressão linear nos 1.051.407 pontos de sobreposição.

### 7.3 Validação da calibração

| Métrica | Hargreaves raw | Hargreaves calibrado |
|---|---|---|
| R² | 0,4216 | 0,8015 |
| MAPE | 21,24% | 10,22% |
| Bias | +17,65% | 0,00% |

A validação out-of-sample (treino 2020-2022, teste 2023-2024) confirmou a estabilidade temporal: R² de 0,8166 no teste, superior ao R² in-sample, indicando ausência de overfitting.

O resíduo por região após calibração global é: S (R²=0,9107, MAPE=9,9%, bias=-1,0%), SE (R²=0,8362, MAPE=9,2%, bias=+4,5%), CO (R²=0,6585, MAPE=10,1%, bias=+6,0%), NE (R²=0,6322, MAPE=10,5%, bias=-6,7%), N (R²=0,2842, MAPE=13,7%, bias=+10,4%).

A região Norte tem desempenho inferior, limitação inerente ao método de Hargreaves em clima úmido (ver 9.3).

### 7.4 Aplicação

A calibração foi aplicada em 525.186 células (2024-W12 a 2026-W01, mais 8 municípios no gap BR-DWGD). A flag `eto_source` foi atualizada para `'hargreaves_calibrado'` nessas células. Os lags de ETo (`eto_sum_lag1` a `eto_sum_lag4`) foram recalculados em toda a base.

---

## 8. Controle de qualidade

### 8.1 Validações implementadas

| Validação | Método | Resultado |
|---|---|---|
| Códigos municipais válidos | Pertencimento à lista IBGE | 0 inválidos |
| Semanas CDC válidas | 1 ≤ semana ≤ 53 | 0 inválidas |
| Total de casos vs oficial | Comparação com série MS | 21.587.091 confirmados |
| Incidência 2024 | Comparação com pico histórico | 2.829/100k |
| População 2010/2022 | Comparação com Censos | 194.749.329 / 210.862.983 |
| Clima vs INMET | Comparação com 3 municípios | OK |
| Correlação clima-casos | Sinal e magnitude esperados | OK |
| Validação cruzada PIB | Razão vs SIDRA nos anos sobrepostos 2010-2021 (série SIDRA cobre 2002-2021; D-05) | 1,000 |
| Calibração Hargreaves | R², MAPE, bias, out-of-sample | R²=0,80, MAPE=10,2%, bias=0,0% |
| Row count final | Comparação com v1 | 7.604.415 (idêntico) |

### 8.2 Validação epidemiológica (sanity check)

**Série temporal** (confrontada com dados do Ministério da Saúde):

| Ano | Incidência | Contexto |
|---|---|---|
| 2013 | 590/100k | Recorde da época |
| 2015 | 650/100k | Surto |
| 2019 | 628/100k | Surto |
| 2024 | 2.829/100k | Maior epidemia da história |

**Gradiente regional** (média 2000-2025): CO (773) > SE (563) > S (352) > N (215) > NE (204).

**Sazonalidade regional**:

| Região | Pico | Meses |
|---|---|---|
| N | Semana 8 | Fev |
| CO | Semana 11 | Mar |
| S/SE | Semana 15 | Abr |
| NE | Semana 17 | Mai |

**Correlação clima × casos** (agregado nacional, 2010-2020):

| Variável | r | Interpretação |
|---|---|---|
| `pr_sum_lag4` | +0,470 | Chuva 4 semanas antes → casos |
| `pr_sum_lag2` | +0,389 | |
| `pr_sum_lag1` | +0,339 | |
| `tmax_mean_lag4` | +0,251 | Temp 4 semanas antes |

A correlação crescente com o lag confirma a hipótese biológica do ciclo Aedes + incubação + notificação (~4 semanas). Esse é o resultado mais robusto para a discussão do artigo.

### 8.3 Verificações de integridade

| Verificação | Resultado |
|---|---|
| Row count vs v1 | 7.604.415 (idêntico) |
| Casos confirmados vs v1 | 21.587.091 (idêntico) |
| `cod_mun` com 7 dígitos | 100% |
| `eto_source='unknown'` | 0 |
| `pib_per_capita <= 0` | 52 células (Guamare/RN 2012) |

---

## 9. Limitações

### 9.1 Subnotificação do SINAN

O SINAN tem subnotificação inerente ao sistema, estimada em 30-70% em algumas regiões, especialmente Norte e Nordeste. Análises de incidência absoluta devem ser interpretadas como incidência de casos notificados, não de casos reais.

### 9.2 Semanas CDC inexistentes (2023-W53; placeholder 2025-W53)

A base contém células rotuladas como 2023-W53 e 2025-W53, mas **essas semanas não existem no calendário CDC standard** (D-07 closed; A-02). Há 11.142 células com `eto_source='missing_*'` e `eto_sum=NULL`. Não reivindicar 2025-W53 como semana CDC válida. A flag `is_transition_week` permite filtrá-las.

### 9.3 Hargreaves calibrado: resíduo por região

O Hargreaves calibrado tem R² global de 0,80, mas o resíduo varia por região: S (0,91), SE (0,84), CO (0,66), NE (0,63), N (0,28). Análises restritas à região Norte devem ser interpretadas com cautela.

### 9.4 IDHM/Gini pós-2010 por forward-fill

IDHM e Gini só existem para 1991, 2000 e 2010. Pós-2010, os valores de 2010 foram forward-fill. Análises que dependem de variação temporal de IDHM/Gini devem restringir-se a 1991, 2000 e 2010, ou usar as versões paralelas `_real` (sem forward-fill). A recomendação do Ipea/PNUD é não imputar.

### 9.5 Anos de transição CDC (1999-W52, 2026-W01)

1999-W52 e 2026-W01 têm `clima_source='brdwgd_original'` mas `eto_sum=NULL`, e `populacao_total=NULL`. A flag `is_transition_week` permite filtrá-las.

### 9.6 Heterogeneidade de fontes climáticas

A base tem 3 fontes climáticas (BR-DWGD original, BR-DWGD Zenodo, NASA POWER). A heterogeneidade introduz descontinuidades nas séries. A flag `clima_source` permite filtrar.

### 9.7 PIB 2000-2001 e 2024-2025 ausentes

`pib_mil_reais` é NaN em 2000-2001 (antes do SIDRA) e 2024-2025 (IBGE postergou para 2027). Análises que dependem de PIB nesses anos são afetadas.

### 9.8 Guamare/RN 2012 com PIB negativo

52 células (1 município × 1 ano × 52 semanas) com `pib_mil_reais=-19.046` e `pib_per_capita=-1.476`. Análises que usam `log(pib_per_capita)` tratarão essas células como NaN (comportamento correto). Análises que usam PIB positivo devem filtrar.

### 9.9 Documentação de material suplementar

Os seguintes arquivos são disponibilizados como material suplementar:
- `mapa_imputacao_pr.csv` (32 municípios imputados)
- Dicionário de dados das 80 colunas ([[04 - DICIONÁRIO DE DADOS]])
- Scripts de reprodutibilidade (ver 10.2)

---

## 10. Reprodutibilidade

### 10.1 Ordem dos scripts

O pipeline é reprodutível na seguinte ordem:

```
1. DATASET DENGUE/baixar_sinan_ftp.py   download .dbc do DATASUS (D-03; extract_sinan_dengue.py MISSING)
2. DATASET DENGUE/dbf_para_parquet_streaming.py    .dbf -> .parquet em chunks
3. DATASET DENGUE/harmonizar_sinan.py              colunas padronizadas
4. DATASET DENGUE/consolidar_sinan.py              26 Parquets -> 1 Parquet
5. DATASET POPULAÇÃO/baixar_população_ftp.py       download .zip do DATASUS
6. DATASET POPULAÇÃO/processar_populacao.py        .dbf -> Parquet + agregados
7. extrair_clima_brdwgd.R           BR-DWGD via brclimr (2000-2020)
8. corrigir_pr_faltante_v3_geografico.py    imputacao 32 municipios
9. baixar_brdwgd_zenodo.py          BR-DWGD Zenodo (2020-2024)
10. baixar_nasa_power.py            NASA POWER (2020-2025)
11. unificar_clima.py               BR-DWGD + NASA
12. agregar_clima_semanal_v2.py     agregacao semanal CDC
13. extrair_pib_sidra.py            PIB municipal (2002-2021)
14. extrair_idhm_odata.py           IDHM via Ipeadata
15. extrair_gini_odata.py           Gini via Ipeadata
16. densidade_demografica.py        pop / area
17. uf_regiao_municipios.py         UF + regiao IBGE
18. reconstruir_sinan_v3.py         agrega SINAN com parser correto
19. fase1_pib_2022_2023.py          PIB 2022-2023 do IBGE FTP
20. fase2_merge_brdwgd.py           merge BR-DWGD Zenodo
21. fase3_merge_pib.py              merge PIB 2022-2023
22. fase2b_hargreaves.py            ETo Hargreaves calibrado
23. validacao_v3.py                 sanity check
```

O tempo total do pipeline é de aproximadamente 8-12 horas, sendo o gargalo a extração do BR-DWGD via R (~4-6h) e o download do BR-DWGD Zenodo (~1h) e NASA POWER (~3-5h).

### 10.2 Materiais suplementares

Os seguintes arquivos são disponibilizados como material suplementar:
- Scripts (ordem acima)
- `mapa_imputacao_pr.csv` (32 municípios)
- Dicionário de dados das 80 colunas ([[04 - DICIONÁRIO DE DADOS]])
- Logs de validação (saídas dos scripts de sanity check)
- Este documento

### 10.3 Ambiente

O pipeline foi executado com:
- Python 3.14.6
- DuckDB 1.5.6
- PyArrow 25.0.0
- pandas 2.3.3
- R 4.6.1 (para `brclimr`)

Os scripts usam apenas bibliotecas de código aberto com versões fixadas.

### 10.4 Disponibilidade de dados

Os dados estão disponíveis publicamente nas fontes originais:
- SINAN: `ftp.datasus.gov.br`
- POPSVS: `ftp.datasus.gov.br`
- BR-DWGD: `github.com/rfsaldanha/brclimr` e Zenodo (DOI 10.5281/zenodo.13906834)
- NASA POWER: `power.larc.nasa.gov`
- Ipeadata: `ipeadata.gov.br`
- IBGE PIB: `ftp.ibge.gov.br/Pib_Municipios/`

A base analítica consolidada é disponibilizada pelos autores mediante solicitação, ou em repositório público após a publicação.

---

## 11. Referências metodológicas

**SINAN e epidemiologia**:
- Sarti, E. et al. (2016). "Dengue no Brasil: tendências e desafios". *Revista de Saúde Pública*.
- Silva, J. et al. (2020). "Subnotificação de dengue no Brasil". *Cadernos de Saúde Pública*.

**BR-DWGD e clima**:
- Xavier, A.C. et al. (2022). "New improved Brazilian daily weather gridded data (1961-2020)". *International Journal of Climatology*.
- Xavier, A.C. et al. (2024). "Zonal Statistics of Weather Indicators for Brazilian Municipalities from the BR-DWGD Project". Zenodo, DOI 10.5281/zenodo.13906834.

**NASA POWER**:
- Correia, T.P. et al. (2024). "Avaliação do NASA POWER para o Brasil". *Revista Brasileira de Meteorologia*.

**Hargreaves e ETo**:
- Hargreaves, G.H.; Samani, Z.A. (1985). "Reference crop evapotranspiration from temperature". *Applied Engineering in Agriculture*.
- Allen, R.G. et al. (1998). "Crop evapotranspiration - Guidelines for computing crop water requirements". FAO Irrigation and Drainage Paper 56.
- Jensen, M.E. et al. (1990). "Evapotranspiration and irrigation water requirements". ASCE Manuals and Reports on Engineering Practice 70.
- Pereira, L.S. et al. (2015). "Crop evapotranspiration estimation with FAO56: Past and future". *Agricultural Water Management*.

**IDHM e Gini**:
- PNUD/Ipea/FJP. "Radar IDHM - Nota metodológica".

**PIB municipal**:
- IBGE. "Produto Interno Bruto dos Municípios 2022-2023". Nota técnica, 19/12/2025.

**Semana epidemiológica**:
- CDC/MMWR. "MMWR Week Fact Sheet".

---

## 12. Notas de versão

| Versão | Data | Mudanças |
|---|---|---|
| 1.0.1 | 07/12/2026 | D-03: `baixar_sinan_ftp` on-disk; D-05/D-07 wording (SIDRA cobertura vs overlap; sem reivindicar 2025-W53 CDC). |
| 1.0 | 10/11/2026 | Documento inicial, consolidando todos os métodos do pipeline |

Este documento deve ser atualizado quando:
- Um método for revisto
- Uma nova fonte de dados for integrada
- Um novo sanity check for adicionado
- Uma limitação for resolvida ou uma nova for identificada

Para contexto sobre o estado geral da base, consultar [[00 - ESTADO ATUAL DO DATASET]]. Para justificativas metodológicas detalhadas, consultar [[02 - DECISÕES E LIMITAÇÕES]]. Para o guia operacional, consultar [[03 - REPRODUTIBILIDADE]]. Para descrição das colunas, consultar [[04 - DICIONÁRIO DE DADOS]].