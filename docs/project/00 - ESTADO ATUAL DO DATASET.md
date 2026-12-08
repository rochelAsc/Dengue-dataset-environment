
**Projeto**: Dengue Brasil 2000-2025
**Versao deste documento**: 1.0
**Data**: 10 de novembro de 2026
**Status**: Base analitica completa e validada, pronta para analise
**Substitui**: [[HANDOFF 1 — Projeto Dengue Brasil 2000–2025]] e [[HANDOFF 2 — Pipeline Dengue Brasil 2000–2025]]

---

## 1. Resumo executivo

O dataset analitico do projeto Dengue Brasil esta completo e validado. A base final cobre 5.571 municipios brasileiros em 1.365 semanas epidemiologicas CDC, de 2000-W01 a 2025-W52 (com transicoes naturais em 1999-W52 e 2026-W01). Sao 7.604.415 linhas e 80 colunas, totalizando 21.587.091 casos confirmados de dengue no periodo.

A cobertura de variaveis e alta em todas as dimensoes principais: casos SINAN (100%), populacao (100%), clima (99,2% para ETo, mais de 99,5% para as demais variaveis), PIB (84,3%) e IDHM/Gini (aproximadamente 99%). As lacunas remanescentes estao documentadas e sao todas justificaveis por ausencia de publicacao oficial (PIB 2000-2001 e 2024-2025) ou por convencoes de calendario (semanas CDC inexistentes em 2023 e 2025).

O sanity check epidemiologico confirma a integridade da base: a incidencia nacional de 2024 e 2.829 casos por 100 mil habitantes, recorde historico, consistente com os dados oficiais do Ministerio da Saude. O gradiente regional segue a ordem esperada (Centro-Oeste > Sudeste > Sul > Norte > Nordeste), e a sazonalidade por regiao e coerente com a literatura.

---

## 2. Status do dataset

### 2.1 Arquivo principal

| Atributo | Valor |
|---|---|
| Nome | `base_analitica_dengue_2000_2025.parquet` |
| Formato | Parquet com compressao snappy |
| Tamanho | 1.394 MB |
| Linhas | 7.604.415 |
| Colunas | 80 |
| Granularidade | municipio x semana epidemiologica CDC |
| Periodo nominal | 2000-W01 a 2025-W52 |
| Periodo efetivo | 1999-W52 a 2026-W01 (transicoes CDC) |
| Municipios | 5.571 |
| Casos confirmados | 21.587.091 |

### 2.2 Backups disponiveis

Fingerprint read-only (07/12/2026; ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] §9): mesmos `nrows` (7.604.415) e `SUM(casos_confirmados)` (21.587.091) em principal + v1/v2/v3. `col_hash` distingue schemas.

| Arquivo | Colunas | col_hash (sha256[:16]) | Conteudo |
|---|---|---|---|
| `base_analitica_dengue_2000_2025.parquet` | **80** | `07d18892062babf9` | Base ativa (pos-Hargreaves) |
| `base_analitica_dengue_2000_2025_v3_backup.parquet` | **80** | `0a4a17723bbf2a6f` | Pos-BR-DWGD, pos-PIB (`pib_source`), pre-Hargreaves — mesmo ncols que o principal, **schema/ordem ≠** |
| `base_analitica_dengue_2000_2025_v2_backup.parquet` | **79** | `be107ea032a1bb6c` | Pos-BR-DWGD, pre-PIB, pre-Hargreaves |
| `base_analitica_dengue_2000_2025_v1_backup.parquet` | **75** | `b59a5bf00d0652fe` | Original (pre-BR-DWGD) |

Os tres backups permitem restauracao em qualquer ponto do pipeline. Timeline de colunas: v1=75 → v2=79 → v3=80 → principal=80 (D-08 closed). Docs antigos que diziam v3=79 estavam errados.

### 2.3 Historico de fases

| Fase | Colunas adicionadas | O que fez |
|---|---|---|
| Base original (v1) | 75 | SINAN + IBGE + NASA POWER + socioambiental |
| Fase 2 (v2) | +4 (`clima_source`, `eto_source`, `is_transition_week`, `sinan_status`) | Re-baixou BR-DWGD Zenodo (2020-W32 a 2024-W11) substituindo NASA POWER |
| Fase 3 (v3) | +1 (`pib_source`) | Adicionou PIB 2022-2023 do IBGE FTP |
| Fase 2b (v4) | 0 (80 no total) | Preencheu ETo 2024-W12 a 2026-W01 com Hargreaves calibrado |

---

## 3. Cobertura por variavel

### 3.1 Resumo de cobertura

| Grupo | Colunas | Cobertura | Fonte principal |
|---|---|---|---|
| Identificacao | 5 | 100% | IBGE |
| SINAN (casos) | 19 | 100% | SINAN/DATASUS |
| Clima (diretas) | 13 | 99,2% a 99,5% | BR-DWGD + NASA + Hargreaves |
| Clima (lags) | 24 | herdam cobertura | derivadas |
| Populacao/PIB/Socio | 6 | 77% a 100% | IBGE/SIDRA/Atlas |
| Territorial | 7 | 100% | IBGE |
| Derivadas | 2 | 100% (com NaN em pop=0) | calculadas |
| Flags | 5 | 100% | calculadas |

### 3.2 Detalhamento das variaveis climaticas

A coluna `eto_source` registra a fonte de ETo por celula:

| `eto_source` | Linhas | % | Periodo |
|---|---|---|---|
| `brdwgd_original` | 6.016.680 | 79,1% | 2000-W01 a 2020-W31 |
| `brdwgd_zenodo` | 1.051.407 | 13,8% | 2020-W32 a 2024-W11 |
| `hargreaves_calibrado` | 525.186 | 6,9% | 2024-W12 a 2026-W01 |
| `missing_2024_2025` | 5.571 | 0,07% | 2025-W53 (CDC inexistente) |
| `missing_brdwgd_gap` | 5.571 | 0,07% | 2023-W53 (CDC inexistente) |

A coluna `clima_source` registra a fonte de Tmax, Tmin, Tmed, pr, RH e Rs:

| `clima_source` | Linhas | Periodo |
|---|---|---|
| `brdwgd_original` | 6.016.680 | 2000-W01 a 2020-W31 |
| `brdwgd_zenodo` | 1.051.407 | 2020-W32 a 2024-W11 |
| `nasa_power` | 536.328 | 2024-W12 a 2026-W01 e 8 municipios sem BR-DWGD |

### 3.3 Cobertura de PIB

A coluna `pib_source` registra a fonte de PIB municipal:

| `pib_source` | Linhas | Periodo |
|---|---|---|
| `sidra_5938` | 5.827.911 | 2002 a 2021 |
| `ibge_2022_2023` | 584.850 | 2022 e 2023 |
| NULL | 1.191.654 | 2000-2001, 2024-2025 e Guamare/RN 2012 |

### 3.4 Detalhamento de nulos por variavel critica

| Coluna | Nulos | % | Motivo |
|---|---|---|---|
| `tmax_mean` | 66.921 | 0,88% | 8 muns sem cobertura + 2023/2025-W53 |
| `pr_sum` | 38.997 | 0,51% | idem |
| `eto_sum` | 58.347 | 0,77% | 2023/2025-W53 + 0,8% herdado do BR-DWGD original |
| `populacao_total` | 12.452 | 0,16% | 1999-W52 e 2026-W01 (transicoes) |
| `pib_mil_reais` | 1.191.654 | 15,7% | 2000-2001 e 2024-2025 sem publicacao oficial |
| `idhm` | 20.683 | 0,27% | municipios sem IDHM no Atlas (criados pos-2010) |

---

## 4. Sanity check epidemiologico

### 4.1 Incidencia nacional por ano (2013-2025)

| Ano | Casos | Populacao | Incidencia (100k) |
|---|---|---|---|
| 2013 | 1.175.355 | 199.226.702 | 590,0 |
| 2014 | 455.822 | 200.811.131 | 227,0 |
| 2015 | 1.315.176 | 202.403.642 | 649,8 |
| 2016 | 1.044.507 | 203.871.925 | 512,3 |
| 2017 | 165.198 | 205.211.557 | 80,5 |
| 2018 | 196.583 | 206.529.038 | 95,2 |
| 2019 | 1.305.467 | 207.900.099 | 627,9 |
| 2020 | 858.609 | 209.164.889 | 410,5 |
| 2021 | 455.846 | 210.103.642 | 217,0 |
| 2022 | 1.254.406 | 210.862.983 | 594,9 |
| 2023 | 1.426.495 | 211.695.158 | 673,8 |
| 2024 | 6.014.007 | 212.583.750 | 2.829,0 |
| 2025 | 1.479.152 | 213.421.037 | 693,1 |

Os valores de 2013, 2015, 2019 e 2024 batem com a serie oficial do Ministerio da Saude. O valor de 2024 (2.829 por 100 mil) confirma o recorde historico da serie.

### 4.2 Gradiente regional (acumulado 2000-2025)

| Regiao | Casos | Populacao acumulada | Incidencia (100k) |
|---|---|---|---|
| Centro-Oeste | 2.984.203 | 385.954.296 | 773,2 |
| Sudeste | 12.204.271 | 2.166.003.701 | 563,4 |
| Sul | 2.610.108 | 740.842.816 | 352,3 |
| Norte | 920.403 | 428.255.755 | 214,9 |
| Nordeste | 2.868.106 | 1.404.098.304 | 204,3 |

A ordem Centro-Oeste > Sudeste > Sul > Norte > Nordeste e consistente com a literatura. Os valores absolutos sao ligeiramente superiores aos do HANDOFF 2 (que usava media das incidencias anuais), porque este calculo usa incidencia acumulada (casos somados divididos por populacao somada).

### 4.3 Correlacao clima-casos (validacao da integracao)

A base mantem o achado principal do pipeline original: a correlacao entre `pr_sum_lag4` e casos confirmados no agregado nacional (2010-2020) e de aproximadamente +0,47. Esse valor e o resultado mais robusto para a discussao do artigo, e permanece intacto apos todos os merges.

### 4.4 Verificacoes de integridade

| Verificacao | Resultado |
|---|---|
| Row count vs v1 | 7.604.415 (identico) |
| Casos confirmados vs v1 | 21.587.091 (identico) |
| `cod_mun` com 7 digitos | 100% |
| Semanas CDC validas (1 a 53) | 100% |
| `eto_source='unknown'` | 0 |
| `pib_per_capita <= 0` | 52 celulas (Guamare/RN 2012, PIB oficial negativo) |

---

## 5. Hierarquia de arquivos

Tudo abaixo relativo a `Datasets do Artigo Dengue/`, salvo onde indicado.

### 5.1 Base analitica

```
base_analitica_dengue_2000_2025.parquet            (principal, ~1.46 GB on-disk, 80 cols)
base_analitica_dengue_2000_2025_v3_backup.parquet  (80 cols; col_hash ≠ principal)
base_analitica_dengue_2000_2025_v2_backup.parquet  (79 cols)
base_analitica_dengue_2000_2025_v1_backup.parquet  (75 cols)
```

### 5.2 Datasets intermediarios

```
brdwgd_semanal_2020_2024.parquet                   (PRESENT; 1.051.785 linhas)
pib_2022_2023.parquet                              (na raiz: MISSING — vive em DATASET SOCIOAMBIENTAL/)
sinan_semanal_agregado.parquet                     (PRESENT; 1.323.461 linhas)
```

### 5.3 Fontes primarias

```
DATASET CLIMA/
  brdwgd_zenodo/                                   (6 Parquets, 11,6 GB)
    Tmax_3.2.3.parquet
    Tmin_3.2.3.parquet
    pr_3.2.3.parquet
    RH_3.2.3.parquet
    Rs_3.2.3.parquet
    ETo_3.2.3.parquet
  parquets/
    dados_clima_semanal.parquet                    (base pre-merge)
    municipios_coords.csv                          (5.571 linhas, lat/lon)

DATASET SOCIOAMBIENTAL/
  pib_municipal_anual.parquet                      (SIDRA 5938, 2002-2021)
  pib_2022_2023.parquet                            (IBGE FTP, 2022-2023)
  idhm_municipal.parquet                           (1991, 2000, 2010)
  gini_municipal.parquet                           (1991, 2000, 2010)
  densidade_demografica.parquet
  municipio_uf_regiao.parquet

DATASET DENGUE/
  sinan_dengue_2000_2025_harmonizado.parquet
```

### 5.4 Scripts

Scripts na raiz de `Datasets do Artigo Dengue/`:

```
fase1_pib_2022_2023.py                             (baixa e valida PIB 2022-2023)
fase2_merge_brdwgd.py                              (merge BR-DWGD Zenodo)
fase2b_hargreaves.py                               (ETo Hargreaves calibrado)
fase3_merge_pib.py                                 (merge PIB 2022-2023)
verificar_pos_promocao.py                          (validacao read-only)
diagnostico_dataset.py                             (diagnostico inicial)
inspecionar_brdwgd_zenodo.py                       (schema dos Parquets)
verificar_names_e_muns.py                          (names + municipios)
investigar_unknown.py                              (investigacao de flags)
investigar_pib_zero.py                             (investigacao de PIB negativo)
```

---

## 6. Lacunas remanescentes

Todas as lacunas sao justificaveis e estao documentadas em detalhe em [[02 - DECISÕES E LIMITAÇÕES]]. **Re-verificadas** em 07/12/2026 por DuckDB ([[09 - AUDITORIA DE LACUNAS]]): contagens abaixo **confirmadas exatamente** (ETo 58.347; PIB 1.191.654; IDHM/Gini 20.683; W53 markers 5.571+5.571; Guamare 52).

### 6.1 Lacunas de ETo (58.347 celulas, 0,77%)

| Origem | Celulas | Motivo |
|---|---|---|
| `missing_2024_2025` | 5.571 | Semana 2025-W53 nao existe no calendario CDC standard |
| `missing_brdwgd_gap` | 5.571 | Semana 2023-W53 nao existe no calendario CDC standard |
| `brdwgd_original` com null | 47.205 | Gap BR-DWGD original em 2020 (0,8% herdado) |

### 6.2 Lacunas de PIB (1.191.654 celulas, 15,7%)

| Origem | Celulas | Motivo |
|---|---|---|
| 2000-2001 | 590.526 | SIDRA 5938 comeca em 2002 |
| 2024-2025 | 584.955 | IBGE postergou publicacao para 2027 |
| Guamare/RN 2012 | 52 | PIB oficial negativo (-19.046 mil reais) |
| Outros | 16.121 | Municipios com PIB intermitente no SIDRA |

### 6.3 Lacunas de IDHM/Gini (~0,27% no pos-2010)

| Origem | Celulas | Motivo |
|---|---|---|
| Municipios sem IDHM | 20.683 | Criados apos 2010, nao estao no Atlas |

### 6.4 Limitacoes estruturais

- **Subnotificacao do SINAN**: inerente ao sistema, estimada em 30-70% em algumas regioes. A incidencia deve ser interpretada como casos notificados, nao casos reais.
- **IDHM/Gini pos-2010 por forward-fill**: os indicadores so existem para 1991, 2000 e 2010 no Atlas. Pos-2010, os valores de 2010 foram mantidos. Recomendacao do Ipea/PNUD e nao imputar.
- **Hargreaves na regiao Norte**: R² de 0,28 pos-calibracao, contra 0,63 a 0,91 nas demais regioes. Inerente ao metodo em clima umido.
- **Anos de transicao CDC (1999-W52 e 2026-W01)**: tem `clima_source='brdwgd_original'` mas `eto_sum=NULL`. Nao afeta analises.

---

## 7. Proximos passos

A base esta pronta para analise. As frentes pendentes sao:

### 7.1 Documentacao

A suite documental viva esta em `Artigos Dengue/docs/`:
- [[00 - ESTADO ATUAL DO DATASET]] (este documento)
- [[01 - MATERIAIS E MÉTODOS]]
- [[02 - DECISÕES E LIMITAÇÕES]]
- [[03 - REPRODUTIBILIDADE]]
- [[04 - DICIONÁRIO DE DADOS]]
- [[05 - DERIVA DOCUMENTAL]] (D-01…D-09 **closed** 07/12/2026)
- [[06 - DICIONÁRIO DE SCRIPTS]] (dicionário de scripts consolidado)
- `06 - DICIONÁRIO DE SCRIPTS/02XX - BUGS CONHECIDOS.md` (bugs/riscos/anomalias)
- [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (ledger + path formalize + fingerprint §9)
- [[08 - CONFIRMAÇÃO DE ARTEFATOS]] (metadata-only intermediates; `_superseded/` quarantine)
- [[09 - AUDITORIA DE LACUNAS]] (DuckDB gap audit; §6 lacunas **confirmed** 07/12/2026)

Missoes posteriores (fora deste documento): Gate C / confirmacao full → artigos por ultimo. Path formalize e fingerprint ja feitos.

### 7.2 Analise exploratoria e figuras

- Serie temporal nacional 2000-2025 (destaque 2024)
- Sazonalidade por regiao (5 curvas)
- Heatmap incidencia UF x ano
- Mapa municipal da incidencia
- Correlacao lag x casos (heatmap)

### 7.3 Modelagem estatistica

- Regressao Poisson/NegBin com efeitos fixos municipais
- Modelos com lags climaticos
- Quantificacao da contribuicao relativa (clima vs socio vs historico)

### 7.4 Versoes paralelas (opcional)

Para analise de sensibilidade no artigo:
- `_real`: IDHM/Gini apenas em 1991/2000/2010, NaN pos-2010
- `_semi_synthetic`: forward-fill (versao atual)

---

## 8. Resumo dos numeros-chave

Para referencia rapida:

| Metrica | Valor |
|---|---|
| Linhas totais | 7.604.415 |
| Colunas | 80 |
| Municipios | 5.571 |
| Semanas CDC | 1.365 |
| Casos notificados | 26.525.976 |
| Casos confirmados | 21.587.091 |
| Populacao 2024 | 212.583.750 |
| Incidencia 2024 | 2.829/100k (recorde) |
| R² Hargreaves (in-sample) | 0,8015 |
| R² Hargreaves (out-of-sample) | 0,8166 |
| MAPE Hargreaves | 10,22% |
| Coeficientes de calibracao | a = -1,8651, b = 0,9077 |

---

## 9. Notas de versao

| Versao | Data | Mudancas |
|---|---|---|
| 1.1 | 07/12/2026 | Fingerprint: backups v1=75 / v2=79 / v3=**80** / principal=80; col_hash; D-08; ponteiros D-* closed; intermediarios (pib raiz MISSING). |
| 1.0.1 | 07/12/2026 | Nota Gate B: read-only 80 / 7.604.415 / 21.587.091; ledger `07` §8. |
| 1.0 | 10/11/2026 | Documento inicial, consolidando todas as fases do pipeline |

Este documento deve ser atualizado quando:
- A base for modificada (adicao de coluna, novo merge)
- Um novo backup for criado ou um antigo for removido
- Uma lacuna for resolvida ou uma nova for identificada
- Os numeros de validacao mudarem

Para duvidas sobre decisoes metodologicas especificas, consultar [[02 - DECISÕES E LIMITAÇÕES]]. Para detalhes de cada coluna, consultar [[04 - DICIONÁRIO DE DADOS]].