# HANDOFF METODOLÓGICO — Pipeline Dengue Brasil 2000–2025

Documento de referência metodológica. Pode ser usado como base para a seção "Materiais e Métodos" do artigo ou como guia de reprodutibilidade para colaboradores.

---

## 1. Visão geral do pipeline

```
┌──────────────────────────────────────────────────────────────────┐
│  FONTES PRIMÁRIAS                                                │
│  ┌──────────┐ ┌──────────┐ ┌─────────────┐ ┌─────────────────┐  │
│  │ SINAN    │ │ IBGE     │ │ BR-DWGD +   │ │ Atlas + SIDRA + │  │
│  │ (casos)  │ │ (pop)    │ │ NASA POWER  │ │ IBGE (socio)    │  │
│  └────┬─────┘ └────┬─────┘ └──────┬──────┘ └────────┬────────┘  │
└───────┼────────────┼──────────────┼─────────────────┼───────────┘
        │            │              │                 │
        ▼            ▼              ▼                 ▼
┌──────────────────────────────────────────────────────────────────┐
│  HARMONIZAÇÃO (por dataset)                                      │
│  - Padronização cod_mun (7 dígitos IBGE)                         │
│  - Padronização temporal (semana CDC/MMWR)                       │
│  - Normalização de codificações (sexo, raça, classificação)      │
│  - Criação de colunas derivadas                                  │
│  - Imputação controlada (32 mun. de clima)                       │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│  AGREGAÇÃO (granularidade comum: município × semana epi)         │
│  - SINAN: 26,5M registros → 1,32M (muni × semana)                │
│  - Clima: 52,9M dias → 7,57M (muni × semana)                     │
│  - Pop/PIB/Socio: 1 valor por município × ano                    │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│  MERGE (grade completa município × semana)                       │
│  - 5.571 municípios × 1.365 semanas = 7.604.415 linhas           │
│  - Left joins sucessivos                                         │
│  - Derivadas finais (incidência, PIB per capita)                 │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
              base_analitica_dengue_2000_2025.parquet
```

---

## 2. Fontes de dados e justificativa

### 2.1 SINAN — Sistema de Informação de Agravos de Notificação

**Fonte**: microdados brutos do DATASUS (`ftp.datasus.gov.br/dissemin/publicos/SINAN/DADOS/FINAIS/`).

**Arquivos**: `DENGBR00.dbc` a `DENGBR25.dbc` (26 arquivos).

**Motivo da escolha**: é a **única fonte nacional individualizada** de notificações de dengue, com variáveis clínicas, laboratoriais, demográficas e de desfecho. Permite desagregação em qualquer nível geográfico (município, bairro, UF, região) e caracterização completa dos casos.

**Estrutura bruta**: três esquemas distintos ao longo do período:

| Período | Colunas | Particularidade |
|---|---|---|
| 2000–2006 | 107 | `CON_CLASSI`, `CON_CRITER`, `CON_EVOLUC` (prefixo `CON_`) |
| 2007–2013 | 67 | `CLASSI_FIN`, `CRITERIO`, `EVOLUCAO` (sem prefixo) |
| 2014–2025 | 121 | Mesmo esquema de 2007-2013 + sinais de alarme e gravidade (`ALRM_*`, `GRAV_*`) |

**Volume**: 26.534.225 registros brutos → 26.525.976 válidos (99,97%).

### 2.2 IBGE — População residente

**Fonte**: estimativas populacionais do DATASUS (`ftp.datasus.gov.br/dissemin/publicos/IBGE/POPSVS/`).

**Arquivos**: `POPSBR00.zip` a `POPSBR25.zip` (26 arquivos, cada um contendo um `.dbf`).

**Motivo da escolha**: essa base é **o padrão adotado pelo Ministério da Saúde** para cálculo de indicadores epidemiológicos. Ela harmoniza internamente os censos de 2000, 2010 e 2022, a contagem de 2007 e as estimativas anuais, resolvendo o problema de lacunas nos anos censitários que afeta o uso direto das tabelas do SIDRA.

**Estrutura**: `COD_MUN`, `ANO`, `SEXO`, `IDADE` (0-80), `POP` — longa, por município × sexo × idade.

**Volume**: 23.461.002 registros → agregado para 144.821 (muni × ano).

**Validação**: totais nacionais batem com as estimativas oficiais do IBGE:

| Ano | População calculada | Referência |
|---|---|---|
| 2010 | 194.749.329 | Censo 2010 |
| 2022 | 210.862.983 | Censo 2022 |
| 2024 | 212.583.750 | Estimativa DOU |
| 2025 | 213.421.037 | Estimativa DOU |

### 2.3 Clima — BR-DWGD + NASA POWER

**Motivo da escolha combinada**: o **BR-DWGD** (Brazilian Daily Weather Gridded Data) é a base oficial brasileira de dados meteorológicos em grade diária (resolução 0,1°), acessada via pacote R `brclimr`. Tem cobertura até **2020-07-31**, deixando um gap de 5 anos. O **NASA POWER** foi escolhido como complemento por ter cobertura global, dados diários e resolução espacial de ~50 km.

**Fontes**:

| Período | Fonte | Cobertura | Variáveis |
|---|---|---|---|
| 2000-01-01 a 2020-07-31 | BR-DWGD | 5.571 municípios | `tmax`, `tmin`, `pr`, `rh`, `eto`, `rs` |
| 2020-08-01 a 2025-12-31 | NASA POWER | 5.571 municípios | `tmax`, `tmin`, `pr`, `rh`, `rs` (**sem ETO**) |

**Extração**: estatísticas zonais por município (BR-DWGD via `fetch_data()`) ou por centroide (NASA POWER via API REST).

**Volume**: 41,88M registros (BR-DWGD) + 11,03M (NASA) = **52,91M diários** → 7,57M semanais.

**Validação empírica**: comparação com INMET (janeiro/2020):

| Município | Chuva calculada | Chuva INMET | Tmax calculada | Tmax INMET |
|---|---|---|---|---|
| São Paulo | 260 mm | ~280 mm | 28,6 °C | ~29 °C |
| Manaus | 233 mm | ~260 mm | 32,6 °C | ~32 °C |
| Porto Alegre | 95 mm | ~110 mm | 31,4 °C | ~31 °C |

**Qualidade NASA POWER** (Correia et al., 2024): R² = 0,949 para precipitação mensal e 0,949 para temperatura mensal vs INMET.

### 2.4 Socioambiental

**IDHM e Gini**: série `ADH_IDHM` e `ADH_GINI` do **Ipeadata** via API OData. Cobrem 1991, 2000 e 2010 (anos de Censo). Interpolação linear para todos os anos 2000–2025, com forward-fill após 2010.

**PIB municipal**: tabela 5938 do SIDRA (variável 37 = PIB a preços correntes). Período 2002–2021 (2022-2023 já disponíveis no FTP do IBGE, podem ser atualizados).

**Densidade demográfica**: população (já calculada) ÷ área territorial (SIDRA tabela 1301, variável 615, ano 2010).

**UF/Região**: API de localidades do IBGE (`servicodados.ibge.gov.br/api/v1/localidades/municipios`), incluindo mesorregião e microrregião.

---

## 3. Harmonização

### 3.1 Padronização geográfica (`cod_mun`)

**Chave universal**: código IBGE de 7 dígitos (formato `UFMMMMD`, onde `D` = dígito verificador).

**Problema encontrado no SINAN**: os microdados brutos trazem o código de **6 dígitos** (sem DV) em parte dos registros. Aplicar `.zfill(7)` cegamente gera códigos inválidos (ex: `110001` → `0110001` em vez de `1100015`).

**Solução**: mapa de-para `6 → 7` construído a partir da lista oficial do IBGE:

```python
mapa_6_para_7 = {c7[:6]: c7 for c7 in muns_oficiais}
```

**Validação**: `cod_mun` final deve estar contido no conjunto dos 5.571 municípios oficiais. Resultado: **0 municípios inválidos** após correção.

### 3.2 Padronização temporal (semana epidemiológica)

**Padrão adotado**: **CDC/MMWR**, também usado pelo SINAN no campo `SEM_NOT`.

**Regras**:
- Semana vai de **domingo a sábado**
- **Semana 1** é a que contém a **primeira quinta-feira** do ano
- Semanas podem chegar a 53 em alguns anos

**Implementação** (`cdc_epiweek`):

```python
# 1. Encontra a quinta-feira da mesma semana de cada data
thursday = date + timedelta(4 - dow_sunday_zeroed)

# 2. Ano epidemiológico = ano dessa quinta-feira
epi_year = thursday.year

# 3. Primeira quinta-feira do ano
first_thursday = jan1 + timedelta(days_to_first_thursday)

# 4. Semana = (thursday - first_thursday) / 7 + 1
```

**Validação em datas de referência**:

| Data | Dia | Resultado | Esperado |
|---|---|---|---|
| 2000-01-01 | Sáb | 1999-W52 | ✓ (semana transicional) |
| 2000-01-02 | Dom | 2000-W01 | ✓ |
| 2004-01-01 | Qui | 2004-W01 | ✓ |
| 2014-12-31 | Qua | 2015-W01 | ✓ (transição de ano) |
| 2020-12-31 | Qui | 2020-W53 | ✓ (ano com 53 semanas) |

**Implicação importante**: as semanas 52/1999 e 1/2026 na base são **transições normais**, não erros.

**SINAN — problema encontrado**: `SEM_NOT` bruto vem em 3 formatos misturados:

| Formato | Exemplo | Frequência |
|---|---|---|
| `YYYYWW` | `202410` | ~90% |
| `WWYYYY` | `492000` | ~10% (2000-2006) |
| `YYWW` | `0201` | <1% |

**Solução**: parser que detecta o formato por registro, verificando se os valores são válidos (ano entre 2000-2025, semana entre 1-53).

### 3.3 Classificação final de casos

**Problema encontrado**: os códigos de classificação final **mudaram em 2014**.

| Período | Campo | Confirmado | Descartado | Ignorado |
|---|---|---|---|---|
| 2000–2006 | `CON_CLASSI` | 1, 2, 3, 4 | 5 | 0, 8, vazio |
| 2007–2013 | `CLASSI_FIN` | 1, 2, 3, 4 | 5 | 0, 8, vazio |
| 2014–2025 | `CLASSI_FIN` | 10, 11, 12, 13 | 5 | 0, 8, vazio |

**Impacto se não corrigido**: parser que só reconhece `10-13` perde **5,7M casos** de 2000-2013.

**Solução**: função `classificar_por_periodo()` que aplica o mapeamento correto conforme `ano_arquivo`.

### 3.4 Padronização demográfica

**Sexo**: `M/F` ou `1/2` → `Masculino/Feminino/Ignorado`

**Raça/cor**: `1=Branca, 2=Preta, 3=Amarela, 4=Parda, 5=Indígena, 0/9=Ignorado`

**Idade**: conversão para anos completos:
- `NU_IDADE` (2000-2006): já em anos
- `NU_IDADE_N` (2007+): codificado como `[unidade][valor]`, onde unidade é 1=horas, 2=dias, 3=meses, 4=anos

**Faixas etárias** (compatíveis entre SINAN e projeções populacionais):

```
<1, 1-4, 5-9, 10-14, 15-19, 20-29, 30-39, 40-49, 50-59, 60-69, 70-79, 80+
```

### 3.5 Imputação de precipitação (32 municípios)

**Problema**: 32 municípios tiveram `pr` 100% `NaN` no BR-DWGD (falha de extração regionalizada).

**Solução**: imputação pelo **vizinho geográfico mais próximo** via distância haversine, restrita à mesma UF.

**Justificativa**: o código IBGE não serve como proxy de proximidade (é atribuído em ordem alfabética). A distância haversine garante proximidade climática real.

**Estatísticas da imputação**:
- Mediana: **15,4 km**
- IQR: **9,2 – 41,2 km**
- Exceção: **Fernando de Noronha (2605459)** — imputado de município a **496 km**, único caso onde a premissa é fraca

**Documentação de material suplementar**: `mapa_imputacao_pr.csv` com pares `cod_faltante → cod_vizinho`.

**Impacto**: 0,57% do total de registros, 0,002% da população (Fernando de Noronha).

---

## 4. Agregação

### 4.1 SINAN → município × semana

**Entrada**: 26.525.976 registros individuais

**Saída**: 1.323.461 linhas (município × ano_epi × semana_epi)

**Variáveis geradas**:

| Variável | Definição |
|---|---|
| `casos_notificados` | Total de notificações |
| `casos_confirmados` | Classificação final = Confirmado |
| `casos_descartados` | Classificação final = Descartado |
| `obitos_dengue` | Evolução = Óbito por dengue |
| `obitos_outras` | Evolução = Óbito por outras causas |
| `hospitalizados` | Hospitalização = Sim |
| `casos_sexo_*` | Distribuição por sexo |
| `casos_idade_*` | Distribuição por faixa etária |

**Cuidado importante**: `sum(min_count=1)` em campos que podem ser todos `NaN`, para não confundir "sem dado" com "zero casos".

### 4.2 Clima → município × semana

**Entrada**: 52.907.787 registros diários

**Saída**: 7.565.418 linhas (município × semana)

**Variáveis agregadas**:

| Variável | Agregação | Justificativa |
|---|---|---|
| `tmax_mean`, `tmin_mean` | **Média** | Temperatura representativa da semana |
| `tmed_mean` | `(tmax + tmin) / 2` | Derivada |
| `pr_sum` | **Soma** (mm) | Acúmulo semanal de chuva |
| `rh_mean` | **Média** | Umidade representativa |
| `eto_sum` | **Soma** (mm) | Demanda evapotranspirativa |
| `rs_mean` | **Média** | Radiação solar |
| `n_dias` | **Contagem** | Dias totais na semana |
| `n_dias_tmax`, `n_dias_pr` | **Contagem de válidos** | Qualidade do dado |

**Lags**: criados com `groupby("cod_mun").shift(n)` para n=1..4, para seis variáveis. Total de 24 colunas de lag.

**Justificativa dos lags**: o ciclo biológico do *Aedes aegypti* (~15 dias ovo→adulto) somado ao período de incubação da dengue (~4-7 dias) e ao atraso de notificação (~7 dias) implica que o efeito climático sobre os casos se manifesta com **2 a 6 semanas de defasagem**. Os lags de 1 a 4 semanas capturam essa janela.

### 4.3 População/PIB/Socio → município × ano

**População**: já em formato muni × ano.

**PIB**: 2002-2021 (SIDRA 5938).

**IDHM/Gini**: interpolação linear entre 1991, 2000 e 2010; forward-fill após 2010 (último valor disponível).

**Densidade**: `populacao_total / area_km2` (área de 2010, praticamente estável no período).

---

## 5. Merge

### 5.1 Construção da grade completa

**Estratégia**: `municípios × semanas_válidas` (produto cartesiano).

**Objetivo**: garantir que semanas **sem casos** (zero) e semanas **sem dados climáticos** (NaN) sejam explicitamente representadas, em vez de omitidas (o que introduziria viés de seleção em modelos).

**Tamanho final**: 5.571 municípios × 1.365 semanas = **7.604.415 linhas**.

### 5.2 Sequência de left joins

```python
base = grade_completa
base = base.merge(sinan_agg,   on=["cod_mun","ano_epi","sem_epi"])  # casos
base = base.merge(clima_sem,   on=["cod_mun","ano_epi","sem_epi"])  # clima
base = base.merge(populacao,   on=["cod_mun","ano_epi"])            # anual
base = base.merge(pib,         on=["cod_mun","ano_epi"])            # anual
base = base.merge(idhm_gini,   on=["cod_mun","ano_epi"])            # anual
base = base.merge(densidade,   on=["cod_mun","ano_epi"])            # anual
base = base.merge(uf_regiao,   on=["cod_mun"])                       # estático
```

**Preenchimento de casos ausentes**: `casos_confirmados` etc. são preenchidos com **0** quando não há registro no SINAN (semana sem notificação = zero casos), preservando a interpretação epidemiológica.

**Variáveis climáticas e socioambientais**: mantidas como `NaN` quando ausentes, para não confundir "sem dado" com "zero".

### 5.3 Derivadas finais

**Incidência**:
```
incidencia_100k = casos_confirmados / populacao_total × 100.000
```

**PIB per capita**:
```
pib_per_capita = (pib_mil_reais × 1000) / populacao_total
```

---

## 6. Controle de qualidade

### 6.1 Validações implementadas

| Validação | Método | Resultado |
|---|---|---|
| Códigos municipais válidos | Pertencimento à lista IBGE | **0 inválidos** |
| Semanas CDC válidas | 1 ≤ semana ≤ 53 | **0 inválidas** |
| Total de casos vs oficial | Comparação com série MS | **21,59M confirmados** ✓ |
| Incidência 2024 | Comparação com pico histórico | **2.829/100k** ✓ |
| População 2010/2022 | Comparação com Censos | ✓ |
| Clima vs INMET | Comparação com 3 municípios | ✓ |
| Correlação clima-casos | Sinal e magnitude esperados | ✓ |

### 6.2 Validação epidemiológica (sanity check)

**Série temporal** (confirmada contra dados do Ministério da Saúde):

| Ano | Incidência | Contexto |
|---|---|---|
| 2013 | 590/100k | Recorde da época |
| 2015 | 650/100k | Surto |
| 2019 | 628/100k | Surto |
| **2024** | **2.829/100k** | **Maior epidemia da história** |

**Gradiente regional** (média 2000-2025): CO (726) > SE (543) > S (328) > N (216) > NE (203)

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
| `pr_sum_lag4` | **+0,470** | Chuva 4 sem antes → casos |
| `pr_sum_lag2` | +0,389 | |
| `pr_sum_lag1` | +0,339 | |
| `tmax_mean_lag4` | +0,251 | Temp 4 sem antes |

**Interpretação**: a correlação crescente com o lag confirma a hipótese biológica do ciclo *Aedes* + incubação + notificação (~4 semanas). Esse é o resultado mais robusto para a discussão do artigo.

---

## 7. Decisões metodológicas para documentar no artigo

### 7.1 Escolha de fontes

1. **SINAN bruto (não TabNet agregado)**: preserva variáveis individuais e permite agregações em qualquer nível geográfico.
2. **POPSVS do DATASUS (não SIDRA direto)**: já harmoniza censos + contagem + estimativas, evitando lacunas nos anos censitários.
3. **BR-DWGD + NASA POWER combinados**: BR-DWGD é a base brasileira oficial; NASA POWER complementa com cobertura global e validação documentada.
4. **Ipeadata para IDHM/Gini**: único repositório programaticamente acessível sem exigir downloads manuais do Atlas.

### 7.2 Limitações a declarar

1. **Clima 2021-2025 (NASA POWER)**: resolução de ~50 km, pode subestimar variabilidade local em municípios pequenos.
2. **`eto_sum` ausente em 2021-2025**: NASA POWER não disponibiliza evapotranspiração de referência. Análises que usam ETO restritas a 2000-2020.
3. **IDHM/Gini interpolados após 2010**: último valor do Censo 2010 mantido por forward-fill. Limitação inerente à ausência de Censo 2020 (adiado para 2022, ainda não processado no Atlas).
4. **PIB ausente em 2022-2025**: SIDRA tem defasagem de ~2 anos. Pode ser atualizado com dados de 2022-2023 já publicados (FTP do IBGE).
5. **32 municípios com precipitação imputada**: 0,57% dos registros. Fernando de Noronha com imputação a 496 km (único caso crítico).
6. **Subnotificação do SINAN**: inerente ao sistema. Estudos apontam subnotificação de 30-70% em algumas regiões, especialmente Norte e Nordeste. Análises de incidência absoluta devem ser interpretadas como **incidência de casos notificados**, não de casos reais.

### 7.3 Reprodutibilidade

**Todos os scripts devem estar versionados** com:
- Ordem de execução
- Versões de bibliotecas (`pandas>=2.0`, `pyarrow>=14.0`, `pysus>=2.11`)
- Registros de execução (outputs de validação)
- Seeds fixados onde há aleatoriedade (não há no pipeline atual)

**Material suplementar**:
- Dicionário de dados (75 colunas)
- `mapa_imputacao_pr.csv` (32 municípios)
- Lista de anos cobertos por fonte (SINAN, BR-DWGD, NASA, IDHM/Gini, PIB)

---

## 8. Fluxo de execução completo (ordem dos scripts)

```bash
# ─── ETAPA 1: SINAN ─────────────────────────────────
1. baixar_sinan_ftp.py              # download .dbc do DATASUS
2. dbf_para_parquet_streaming.py    # .dbf → .parquet em chunks
3. harmonizar_sinan.py              # colunas padronizadas
4. consolidar_sinan.py              # 26 Parquets → 1 Parquet

# ─── ETAPA 2: População ────────────────────────────
5. baixar_populacao_ftp.py          # download .zip do DATASUS
6. processar_populacao.py           # .dbf → Parquet + agregados

# ─── ETAPA 3: Clima ────────────────────────────────
7. extrair_clima_brdwgd.R           # BR-DWGD via brclimr (2000-2020)
8. corrigir_pr_faltante_v3_geografico.py  # imputação 32 municípios
9. baixar_nasa_power.py             # NASA POWER (2020-2025, com rate limit)
10. unificar_clima.py                # BR-DWGD + NASA
11. agregar_clima_semanal_v2.py      # agregação semanal CDC

# ─── ETAPA 4: Socioambiental ───────────────────────
12. extrair_pib_sidra.py             # PIB municipal (2002-2021)
13. extrair_idhm_odata.py            # IDHM via Ipeadata
14. extrair_gini_odata.py            # Gini via Ipeadata
15. densidade_demografica.py         # pop / área
16. uf_regiao_municipios.py          # UF + região IBGE

# ─── ETAPA 5: Merge final ──────────────────────────
17. reconstruir_sinan_v3.py          # agrega SINAN com parser correto
18. merge_final.py                   # base analítica consolidada
19. validacao_v3.py                  # sanity check
```

**Duração total do pipeline**: ~8-12 horas (o gargalo é a extração do BR-DWGD via R, ~4-6h, e o retry do NASA POWER, ~3-5h).

---

## 9. Saída final

**Arquivo**: `base_analitica_dengue_2000_2025.parquet`

| Atributo | Valor |
|---|---|
| Linhas | 7.604.415 |
| Colunas | 75 |
| Tamanho | 1,36 GB (Parquet/snappy) |
| Período | 2000-01-01 a 2025-12-31 |
| Municípios | 5.571 |
| Granularidade | município × semana epidemiológica |
| Casos confirmados | 21.587.091 |

**Compatível com**: Python (`pandas`, `pyarrow`), R (`arrow`, `duckdb`), DuckDB, Spark.

**Pronta para**: análise exploratória, modelagem estatística (regressão Poisson/NegBin), séries temporais, ML, georreferenciamento (via join com shapefile IBGE).