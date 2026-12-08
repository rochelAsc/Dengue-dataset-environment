
**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.0
**Data**: 10 de novembro de 2026
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Documento complementar**: [[00 - ESTADO ATUAL DO DATASET]] (visão executiva), [[01 - MATERIAIS E MÉTODOS]] (texto para o artigo), [[04 - DICIONÁRIO DE DADOS]] (descrição das colunas)

---

## 1. Como usar este documento

Este documento registra as decisões metodológicas que moldaram o dataset, com as justificativas para cada escolha e as limitações que delas decorrem. O objetivo é triplo:

1. **Rastreabilidade**: daqui a dois anos, quando você ou um colaborador perguntar "por que 2024-2025 usa Hargreaves?", a resposta está aqui.
2. **Defesa em revisão**: se um revisor questionar uma escolha metodológica, a justificativa e a referência estão documentadas.
3. **Base para a discussão do artigo**: as limitações aqui listadas alimentam diretamente a seção de limitações do artigo.

O documento está organizado por área temática (fontes, harmonização, clima, PIB, socioambiental), não por ordem cronológica. Ao final, há uma seção de limitações consolidadas e uma seção de decisões pendentes.

Convenções:
- **Decisão**: o que foi feito
- **Justificativa**: por que foi feito
- **Alternativas consideradas**: o que foi descartado e por quê
- **Limitação decorrente**: o que essa decisão implica

---

## 2. Decisões sobre fontes de dados

### 2.1 SINAN bruto (não TabNet agregado)

**Decisão**: usar os microdados brutos do SINAN/DATASUS em vez das tabulações agregadas do TabNet.

**Justificativa**: o SINAN bruto preserva variáveis individuais (sexo, raça, idade, classificação final, evolução, hospitalização, sinais de alarme), permitindo agregações em qualquer nível geográfico (município, bairro, UF, região) e caracterização completa dos casos. O TabNet só disponibiliza tabelas pré-agregadas, o que limitaria a análise.

**Alternativas consideradas**: TabNet (descartado pela falta de granularidade), SINAN por UF (descartado pela fragmentação em 27 arquivos).

**Limitação decorrente**: os microdados brutos exigem harmonização manual (mapa 6→7 de `cod_mun`, parser de `SEM_NOT` em três formatos, classificação por período). Esse trabalho foi feito e documentado na seção 3.

### 2.2 POPSVS do DATASUS (não SIDRA direto)

**Decisão**: usar as estimativas populacionais do DATASUS/POPSVS em vez das tabelas do SIDRA.

**Justificativa**: o POPSVS é o padrão adotado pelo Ministério da Saúde para cálculo de indicadores epidemiológicos. Ele harmoniza internamente os censos de 2000, 2010 e 2022, a contagem de 2007 e as estimativas anuais, resolvendo o problema de lacunas nos anos censitários que afeta o uso direto do SIDRA.

**Alternativas consideradas**: SIDRA tabela 6579 (descartado pelas lacunas nos anos censitários), projeções do IBGE (descartado por não serem o padrão do Ministério da Saúde).

**Limitação decorrente**: nenhuma relevante. O POPSVS é a fonte mais adequada para o propósito.

### 2.3 BR-DWGD + NASA POWER + BR-DWGD Zenodo

**Decisão**: combinar três fontes climáticas ao longo do período:

- **BR-DWGD original** (2000-W01 a 2020-W31): base oficial brasileira, resolução de 0,1°.
- **BR-DWGD Zenodo** (2020-W32 a 2024-W11): versão processada do BR-DWGD 3.2.3 com estatísticas zonais por município, baixada do Zenodo.
- **NASA POWER** (2024-W12 a 2026-W01 + 8 municípios sem BR-DWGD): reanálise global, resolução de ~50 km.

**Justificativa**:
- O BR-DWGD original cobre até 2020-07-31 (informação inicial dos handoffs).
- O BR-DWGD Zenodo (registro 13906834, publicado em 09/10/2024) estende a cobertura até 2024-03-20.
- O NASA POWER complementa o período 2024-W12 a 2026-W01 e os 8 municípios sem cobertura BR-DWGD.
- A escolha do BR-DWGD como fonte primária se justifica por ser a base oficial brasileira, com validação documentada e resolução espacial superior.

**Alternativas consideradas**:
- **Usar apenas NASA POWER em todo o período**: descartado porque o BR-DWGD é mais preciso para o Brasil (resolução ~10 km vs ~50 km).
- **Usar apenas BR-DWGD original + Hargreaves**: descartado porque o BR-DWGD Zenodo tem dados observados para 2020-2024, que são preferíveis a Hargreaves.
- **Usar ERA5-Land**: descartado porque tem vieses próprios vs BR-DWGD no Brasil, exigindo calibração equivalente (ver seção 5.3).

**Limitação decorrente**: a base tem três fontes climáticas, o que introduz heterogeneidade. A flag `clima_source` permite filtrar por fonte. A validação cruzada (BR-DWGD Zenodo vs NASA POWER em 2023-06-15) mostrou diferenças de até 1,5°C em Tmax e até 57% em pr (Porto Alegre), compatíveis com as diferenças de resolução.

### 2.4 Ipeadata para IDHM e Gini

**Decisão**: usar a série `ADH_IDHM` e `ADH_GINI` do Ipeadata (Atlas do Desenvolvimento Humano) em vez de baixar diretamente do site do Atlas.

**Justificativa**: o Ipeadata é o único repositório programaticamente acessível (API OData) sem exigir downloads manuais. A série cobre 1991, 2000 e 2010 (anos de Censo).

**Alternativas consideradas**: download manual do Atlas (descartado pela falta de automação), série PNAD do Radar IDHM (descartado por não ter desagregação municipal).

**Limitação decorrente**: a série só existe para 1991, 2000 e 2010. Pós-2010, os valores foram forward-fill do valor de 2010. Ver seção 6 para detalhes.

### 2.5 IBGE FTP para PIB 2022-2023

**Decisão**: baixar a base de dados 2010-2023 do FTP do IBGE (`base_de_dados_2010_2023_xlsx.zip`) em vez de usar o SIDRA.

**Justificativa**: o SIDRA pode estar bloqueado por Cloudflare, e a base do FTP é a fonte oficial da edição 2022-2023. A base do FTP tem 77.965 linhas e 43 colunas, cobrindo todos os 5.570 municípios com PIB em 2010-2023.

**Alternativas consideradas**: SIDRA 5938 (descartado pelo bloqueio Cloudflare), tabelas completas fragmentadas (descartadas por serem "Top 100", não a base completa).

**Limitação decorrente**: a edição 2022-2023 do IBGE não inclui a abertura setorial (agro/indústria/serviços), apenas PIB total e PIB per capita. Para o `pib_mil_reais`, isso é suficiente.

---

## 3. Decisões sobre harmonização

### 3.1 Semana epidemiológica CDC/MMWR

**Decisão**: adotar o padrão CDC/MMWR para semanas epidemiológicas: semana vai de domingo a sábado, semana 1 é a que contém a primeira quinta-feira do ano, semanas podem chegar a 53.

**Justificativa**: é o padrão usado pelo SINAN no campo `SEM_NOT`. Usar outro padrão (ISO, por exemplo) criaria inconsistência entre casos e clima.

**Alternativas consideradas**: semana ISO (descartado por não ser o padrão do SINAN), semana calendário (descartado por não refletir a dinâmica epidemiológica).

**Limitação decorrente**: células 2023-W53 / placeholder 2025-W53 aparecem na base mas não existem no calendário CDC standard (D-07). Ver seção 7.2.

### 3.2 Mapa 6→7 de `cod_mun`

**Decisão**: corrigir o `cod_mun` de 6 dígitos do SINAN usando um mapa construído a partir da lista oficial do IBGE, em vez de `.zfill(7)`.

**Justificativa**: o `.zfill(7)` cego produz códigos inválidos (ex: `110001` → `0110001` em vez de `1100015`). O mapa `{c7[:6]: c7 for c7 in muns_oficiais}` garante correspondência correta.

**Alternativas consideradas**: `.zfill(7)` (descartado por gerar códigos inválidos).

**Limitação decorrente**: nenhuma. Após correção, 0 municípios inválidos.

### 3.3 Parser de `SEM_NOT` em três formatos

**Decisão**: implementar parser que detecta o formato de `SEM_NOT` por registro (`YYYYWW`, `WWYYYY`, `YYWW`).

**Justificativa**: o `SEM_NOT` bruto vem em três formatos misturados ao longo do período: `YYYYWW` (~90%, ex: `202410`), `WWYYYY` (~10%, 2000-2006, ex: `492000`), `YYWW` (<1%, ex: `0201`).

**Alternativas consideradas**: parser único (descartado por falhar em ~10% dos registros).

**Limitação decorrente**: nenhuma. Após correção, todas as semanas CDC válidas (1 a 53).

### 3.4 Classificação por período

**Decisão**: aplicar mapeamento de classificação final que distingue 2000-2013 (códigos 1-4 confirmado, 5 descartado) de 2014-2025 (códigos 10-13 confirmado, 5 descartado).

**Justificativa**: os códigos de classificação final mudaram em 2014. Um parser que só reconhece 10-13 perde 5,7 milhões de casos de 2000-2013.

**Alternativas consideradas**: parser único (descartado pela perda de 5,7 milhões de casos).

**Limitação decorrente**: nenhuma. Após correção, 21.587.091 casos confirmados (antes só 15,9 milhões).

### 3.5 Imputação de `pr` em 32 municípios

**Decisão**: imputar `pr` para 32 municípios que tinham 100% de NaN no BR-DWGD, usando vizinho geográfico mais próximo via distância haversine, restrita à mesma UF.

**Justificativa**: o `brclimr` falhou em 32 municípios (sem estação meteorológica próxima). O código IBGE não serve como proxy de proximidade (é atribuído em ordem alfabética), então a distância haversine garante proximidade climática real.

**Alternativas consideradas**: `.zfill(7)` cego (descartado), interpolação por média estadual (descartado por perder variabilidade local).

**Limitação decorrente**: Fernando de Noronha (2605459) foi imputado de município a 496 km, único caso crítico (0,002% da população). Documentado em `mapa_imputacao_pr.csv`.

---

## 4. Decisões sobre merge

### 4.1 Grade completa município × semana

**Decisão**: construir grade completa de 5.571 municípios × 1.365 semanas = 7.604.415 linhas, com left joins sucessivos.

**Justificativa**: garantir que semanas sem casos (zero) e semanas sem dados climáticos (NaN) sejam explicitamente representadas, em vez de omitidas. Omitir semanas com zero casos introduziria viés de seleção em modelos.

**Alternativas consideradas**: inner join (descartado por omitir semanas com zero casos).

**Limitação decorrente**: a grade inclui semanas de transição (1999-W52, 2026-W01) que não pertencem ao período nominal. A flag `is_transition_week` permite filtrá-las.

### 4.2 Preenchimento de casos com 0

**Decisão**: preencher `casos_confirmados` e correlatas com 0 quando não há registro no SINAN.

**Justificativa**: semana sem notificação = zero casos, interpretação epidemiológica correta. Diferente de "sem dado", que seria NaN.

**Alternativas consideradas**: manter NaN (descartado por confundir "sem dado" com "zero casos").

**Limitação decorrente**: nenhuma.

### 4.3 Clima e socioambiental mantidos como NaN

**Decisão**: manter `NaN` em variáveis climáticas e socioambientais quando ausentes.

**Justificativa**: clima e socioambiental são variáveis contínuas; NaN significa "sem dado", não "zero". Preencher com 0 introduziria viés (temperatura 0°C, precipitação 0 mm, PIB 0).

**Alternativas consideradas**: preencher com média (descartado por introduzir viés).

**Limitação decorrente**: a cobertura de cada variável é menor que 100% (ver [[00 - ESTADO ATUAL DO DATASET]], seção 3).

### 4.4 Recalcular lags após cada merge de clima

**Decisão**: recalcular os 24 lags após cada fase que altera variáveis climáticas (fase 2 e fase 2b).

**Justificativa**: os lags dependem dos valores da semana anterior. Se o valor da semana T-1 muda, o lag da semana T muda. Recalcular após o merge garante consistência.

**Alternativas consideradas**: calcular lags apenas no final (descartado por arriscar inconsistência se um merge intermediário não for seguido de recálculo).

**Limitação decorrente**: nenhuma. Os lags foram recalculados nas duas fases.

---

## 5. Decisões sobre clima

### 5.1 Re-baixar BR-DWGD Zenodo (2020-W32 a 2024-W11)

**Decisão**: baixar os 6 Parquets do BR-DWGD Zenodo (registro 13906834, v2, publicado em 09/10/2024) e usá-los para substituir NASA POWER no período 2020-W32 a 2024-W11.

**Justificativa**: o BR-DWGD Zenodo cobre até 2024-03-20, muito além do BR-DWGD original (2020-07-31). Substituir NASA POWER por BR-DWGD reduz o gap de Hargreaves de 5,4 anos para 21 meses, e melhora a qualidade em 3,6 anos.

**Alternativas consideradas**:
- **Manter NASA POWER em 2020-2024**: descartado por perder precisão em 3,6 anos.
- **Re-baixar BR-DWGD original estendido**: descartado porque a versão estendida não está disponível no `brclimr` (que não retornou dados para 2024).

**Limitação decorrente**: a base tem agora 3 fontes climáticas (BR-DWGD original, BR-DWGD Zenodo, NASA POWER) em vez de 2. A flag `clima_source` rastreia a fonte.

### 5.2 Escolha da estatística `_mean` no BR-DWGD Zenodo

**Decisão**: usar a estatística `*_mean` dos Parquets Zenodo, não `*_min`, `*_max`, `*_stdev`, `*_count` ou `*_sum`.

**Justificativa**:
- `_mean` é a média espacial do indicador sobre os pixels do município, exatamente o que NASA POWER fornece.
- `_sum` (só para pr) é a soma sobre os pixels, unidade mm·pixel/dia, não precipitação semanal.
- `_count` é o número de pixels válidos ponderado por área, não valor climático.
- `_min`, `_max`, `_stdev` são estatísticas espaciais, não valores representativos.

**Alternativas consideradas**:
- **Usar `_sum` para `pr`**: descartado porque daria valores absurdos (65.126 mm/dia).
- **Usar `_max` para Tmax**: descartado porque daria o máximo espacial, não a média municipal.

**Limitação decorrente**: a agregação semanal correta é: AVG para Tmax, Tmin, Tmed, RH, Rs; SUM para pr e ETo (soma dos 7 dias de `_mean`).

### 5.3 Hargreaves calibrado para 2024-2025 (Opção C2)

**Decisão**: preencher `eto_sum` de 2024-W12 a 2026-W01 com Hargreaves calibrado por regressão linear contra BR-DWGD, usando os coeficientes `a = -1,8651`, `b = 0,9077`.

**Justificativa**:
- O BR-DWGD não cobre 2024-W12 a 2026-W01.
- O NASA POWER não fornece ETo.
- Hargreaves raw tem viés de +17,65% (superestima ETo em clima úmido), consistente com a literatura.
- A calibração afim remove o viés sistemático médio (bias residual de 0%), preserva a correlação (0,8953) e atinge R² de 0,80 (in-sample) e 0,82 (out-of-sample).
- A calibração é a prática recomendada pela literatura de Hargreaves quando há período de sobreposição disponível.

**Alternativas consideradas**:
- **Opção A (manter NaN)**: descartado porque perderia ETo no ano de maior epidemia da história (2024).
- **Opção B (correção de escala × 0,85)**: descartado porque não ajusta a variabilidade, só o bias médio.
- **Opção D (calibração por região)**: descartado por complexidade desproporcional ao ganho (R² marginal).
- **Opção E (ERA5-Land com Penman-Monteith)**: descartado porque tem vieses próprios vs BR-DWGD, exigindo calibração equivalente.
- **Opção F (Machine Learning)**: descartado por risco de overfitting e ganho marginal sobre Hargreaves calibrado.

**Limitação decorrente**: ver seção 7.3.

### 5.4 Não usar calibração regional

**Decisão**: usar calibração global (`a`, `b` únicos para todos os municípios), não calibração por região.

**Justificativa**: a calibração global atinge R² de 0,80, que é o máximo teoricamente atingível com uma transformação linear de Hargreaves (igual a r²). A calibração regional (Opção D) atingiria R² marginalmente superior, mas com complexidade desproporcional (5 ou 27 pares de coeficientes, justificativa mais difícil em revisão).

**Alternativas consideradas**: calibração por região (5 pares), calibração por UF (27 pares). Descartadas por complexidade.

**Limitação decorrente**: resíduo por região varia (S: R²=0,91, SE: 0,84, CO: 0,66, NE: 0,63, N: 0,28). A região Norte tem desempenho inferior, inerente ao método de Hargreaves em clima úmido. Documentado em 7.3.

---

## 6. Decisões sobre PIB

### 6.1 Preencher PIB 2022-2023

**Decisão**: baixar e mergear PIB 2022-2023 do FTP do IBGE, publicado em 19/12/2025.

**Justificativa**: os dois anos são os mais recentes com publicação oficial. A base do FTP é completa (5.570 municípios), validada por razão 1,000 contra a série do SIDRA nos anos sobrepostos (2010-2021). A cobertura SIDRA da série municipal é 2002–2021; 2010–2021 é só a janela de overlap/validação (D-05 closed).

**Alternativas consideradas**: SIDRA 5938 (descartado pelo bloqueio Cloudflare).

**Limitação decorrente**: a edição 2022-2023 não inclui abertura setorial. Para o `pib_mil_reais`, é suficiente.

### 6.2 Manter PIB 2000-2001 como NaN

**Decisão**: manter `pib_mil_reais = NULL` para 2000 e 2001.

**Justificativa**: a série SIDRA 5938 começa em 2002. Backfill com o valor de 2002 introduziria viés de série nominal, porque o Brasil teve crise cambial em 1999-2002 e o PIB nominal cresceu de forma irregular. Para municípios pequenos, a dependência de transferências e agropecuária torna a série ainda mais volátil.

**Alternativas consideradas**: backfill com PIB 2002 (descartado por viés), interpolação com PIB estadual (descartado por perder granularidade).

**Limitação decorrente**: `pib_mil_reais` e `pib_per_capita` são NaN em 2000-2001.

### 6.3 Manter PIB 2024-2025 como NaN

**Decisão**: manter `pib_mil_reais = NULL` para 2024 e 2025.

**Justificativa**: o IBGE postergou a divulgação do PIB municipal de 2024-2025 para 2027 (nota oficial). Não há fonte oficial disponível. Inferência via deflator estadual + taxa de crescimento introduziria erro não quantificável.

**Alternativas consideradas**: inferência via taxa estadual (descartado por erro não quantificável), interpolação linear (descartado por falta de âncora).

**Limitação decorrente**: `pib_mil_reais` e `pib_per_capita` são NaN em 2024-2025. Pesquisar métodos de completude confiáveis em trabalho futuro.

### 6.4 Manter Guamare/RN 2012 negativo

**Decisão**: manter `pib_mil_reais = -19.046` (R$ -19 milhões) para Guamare/RN em 2012.

**Justificativa**: é dado oficial do IBGE/SIDRA, refletindo ajuste contábil de royalties petrolíferos. Não é erro do pipeline.

**Alternativas consideradas**: zerar (descartado por perder informação), NaN (descartado por inconsistência com `pib_source='sidra_5938'`).

**Limitação decorrente**: 52 células (1 município × 1 ano × 52 semanas) com `pib_per_capita` negativo. Análises que usam `log(pib_per_capita)` devem tratar (-19.046 produziria NaN, o que é o comportamento correto).

---

## 7. Limitações consolidadas

### 7.1 Subnotificação do SINAN

**Descrição**: o SINAN tem subnotificação inerente ao sistema, estimada em 30-70% em algumas regiões, especialmente Norte e Nordeste.

**Impacto**: a incidência deve ser interpretada como incidência de casos notificados, não de casos reais. Análises de incidência absoluta são afetadas.

**Mitigação**: declarar explicitamente no artigo. Considerar análise de sensibilidade com correção de subnotificação (se dados de prevalência estiverem disponíveis).

**Referência**: literatura sobre subnotificação de dengue no Brasil (Sarti et al., 2016; Silva et al., 2020).

### 7.2 Semanas CDC inexistentes (2023-W53; placeholder 2025-W53)

**Descrição**: a base contém células rotuladas 2023-W53 e 2025-W53, mas **não** existem no calendário CDC standard (D-07 closed; A-02). A semana 53 de 2023 não existe (2023-12-31 é domingo, pertence a 2024-W01); 2025 também não tem W53 sob CDC standard — não reivindicar 2025-W53 como semana válida.

**Impacto**: 11.142 células com `eto_source='missing_*'` e `eto_sum=NULL`. Não há casos atribuídos a essas semanas (as notificações estão em 2024-W01 e 2026-W01).

**Mitigação**: documentar. Filtrar por `is_transition_week = FALSE` em análises que não devem incluir transições. A flag `eto_source` permite identificar as células afetadas.

### 7.3 Hargreaves calibrado: resíduo por região

**Descrição**: o Hargreaves calibrado tem R² global de 0,80, mas o resíduo varia por região: S (0,91), SE (0,84), CO (0,66), NE (0,63), N (0,28).

**Impacto**: análises restritas à região Norte devem ser interpretadas com cautela. O Hargreaves não captura a influência de umidade e vento, que são particularmente importantes em clima tropical úmido.

**Mitigação**: declarar no artigo. Considerar calibração regional (Opção D) como análise de sensibilidade, se o artigo focar em N.

**Referência**: literatura sobre Hargreaves em clima úmido (Jensen et al., 1990; Allen et al., 1998; Pereira et al., 2015).

### 7.4 IDHM/Gini pós-2010 por forward-fill

**Descrição**: IDHM e Gini só existem para 1991, 2000 e 2010. Pós-2010, os valores de 2010 foram forward-fill.

**Impacto**: análises que dependem de variação temporal de IDHM/Gini devem restringir-se a 1991, 2000 e 2010, ou usar as versões paralelas `_real` (sem forward-fill).

**Mitigação**: o Ipea/PNUD recomenda não imputar. O forward-fill é a opção operacional para manter a base completa. Documentar como limitação.

**Referência**: nota metodológica do Radar IDHM (Ipea/PNUD/FJP).

### 7.5 Anos de transição CDC (1999-W52, 2026-W01)

**Descrição**: 1999-W52 e 2026-W01 têm `clima_source='brdwgd_original'` mas `eto_sum=NULL`, e `populacao_total=NULL`.

**Impacto**: não afetam análises de incidência (a flag `is_transition_week` permite filtrá-las), mas podem afetar análises que não filtram.

**Mitigação**: documentar. Filtrar por `is_transition_week = FALSE` em análises de incidência.

### 7.6 Heterogeneidade de fontes climáticas

**Descrição**: a base tem 3 fontes climáticas (BR-DWGD original, BR-DWGD Zenodo, NASA POWER) em vez de 1. A heterogeneidade introduz descontinuidades nas séries.

**Impacto**: análises que assumem homogeneidade da série podem ser afetadas. A flag `clima_source` permite filtrar.

**Mitigação**: documentar. A validação cruzada (BR-DWGD Zenodo vs NASA POWER em 2023-06-15) mostrou diferenças compatíveis com as resoluções.

### 7.7 Subnotificação e sazonalidade

**Descrição**: a sazonalidade regional (N: fev, CO: mar, S/SE: abr, NE: mai) é observada nos dados notificados, mas a subnotificação pode variar sazonalmente, afetando a magnitude (não a fase) do pico.

**Impacto**: a fase do pico é robusta; a magnitude é afetada.

**Mitigação**: declarar no artigo. Considerar análise de sensibilidade.

### 7.8 PIB 2000-2001 e 2024-2025 ausentes

**Descrição**: `pib_mil_reais` é NaN em 2000-2001 (antes do SIDRA) e 2024-2025 (IBGE postergou para 2027).

**Impacto**: análises que dependem de PIB nesses anos são afetadas. `pib_per_capita` também é NaN.

**Mitigação**: documentar. Análises que usam PIB devem restringir-se a 2002-2023.

### 7.9 Guamare/RN 2012 com PIB negativo

**Descrição**: 52 células (1 município × 1 ano × 52 semanas) com `pib_mil_reais=-19.046` e `pib_per_capita=-1.476`.

**Impacto**: análises que usam `log(pib_per_capita)` tratarão essas células como NaN (comportamento correto). Análises que usam PIB positivo devem filtrar.

**Mitigação**: documentar. Filtrar por `pib_per_capita > 0` em análises que requerem PIB positivo.

---

## 8. Bugs históricos resolvidos

Esta seção documenta os bugs que foram encontrados e corrigidos ao longo do pipeline. Serve como referência para não repetir.

### 8.1 Bugs do pipeline original (HANDOFF 1)

1. **SINAN cod_mun 6→7**: `.zfill(7)` cego gerava códigos inválidos. Corrigido com mapa IBGE.
2. **SINAN SEM_NOT 3 formatos**: parser único falhava em ~10% dos registros. Corrigido com parser adaptativo.
3. **SINAN classificação por período**: parser único perdia 5,7M casos de 2000-2013. Corrigido com mapeamento por período.
4. **Clima pr 100% NaN em 32 muns**: `brclimr` falhou. Corrigido com imputação por haversine.
5. **Clima cobertura 2021-2025**: BR-DWGD só cobria até 2020-07. Corrigido com NASA POWER (primeira versão).
6. **NASA POWER sem ETO**: `eto_sum` NaN em 2021-2025. Corrigido com Hargreaves (primeira versão).
7. **Agregação sum retorna 0 quando tudo NaN**: Corrigido com `min_count=1`.
8. **Encoding Windows (cp1252)**: `print` com `⚠` falhava. Corrigido com ASCII.

### 8.2 Bugs da fase 2 (merge BR-DWGD)

1. **`sep` shadowing em `main()`**: `sep` era variável local, causava `UnboundLocalError`. Corrigido renomeando para `delim`.
2. **`eto_source='nasa_power'` onde `eto_sum=NULL`**: flag mentia. Corrigido com `CASE` explícito para `missing`.
3. **`clima_source` baseado no join**: células com BR-DWGD mas `pr_sum=NULL` eram classificadas como `brdwgd_zenodo`. Corrigido com `d.pr_sum IS NOT NULL`.
4. **`lookup_df['date']` como `date`**: DuckDB inferia `VARCHAR`, JOIN falhava silenciosamente. Corrigido com `datetime64` e `CAST`.
5. **Sem verificação de unicidade em `brdwgd_weekly`**: duplicatas multiplicariam linhas no merge. Corrigido com verificação.
6. **`n_dias_tmed_mean` computado e dropado**: desperdício. Removido.
7. **`OUT_PARQUET` sobrescrito sem aviso**: adicionado prompt.
8. **`SELECT count(*) FROM ...` sem `AS n`**: `ORDER BY n DESC` falhava. Corrigido com `AS n`.

### 8.3 Bugs da fase 3 (merge PIB)

1. **`JOIN` usa `d.ano_epi`**: coluna do `pib_2022_2023.parquet` é `ano`, não `ano_epi`. Corrigido.
2. **`sanity_incidencia` usa `read_parquet('{table}')`**: passava nome de tabela, não arquivo. Corrigido para `FROM {table}`.
3. **`* EXCLUDE` ambíguo em JOIN**: `*` expandia para `b` e `d`. Corrigido com `b.* EXCLUDE`.
4. **`casos_ano` sem filtro `populacao_total > 0`**: inconsistente com `pop_ano`. Corrigido.

### 8.4 Bugs da fase 2b (Hargreaves)

Nenhum bug bloqueante. O script foi revisado em detalhe e passou em todos os checks. As observações não-críticas foram documentadas.

---

## 9. Decisões pendentes

### 9.1 Versões paralelas `_real` e `_semi_synthetic`

**Decisão pendente**: criar duas versões da base para análise de sensibilidade:
- `_real`: IDHM/Gini apenas em 1991/2000/2010, NaN pós-2010.
- `_semi_synthetic`: forward-fill (versão atual).

**Justificativa**: transparência sobre o que é observado vs imputado. O Ipea/PNUD recomenda não imputar; a versão `_real` segue essa recomendação, enquanto a `_semi_synthetic` mantém a base completa.

**Status**: pendente. Pode ser feita em ~30 min.

### 9.2 Calibração regional (Opção D)

**Decisão pendente**: avaliar calibração regional do Hargreaves (5 pares de coeficientes por região) vs calibração global.

**Justificativa**: a região N tem R²=0,28 com calibração global. A calibração regional poderia elevar esse valor.

**Status**: pendente. Só vale a pena se o artigo focar em N ou se um revisor questionar.

### 9.3 Métodos de completude de PIB 2024-2025

**Decisão pendente**: pesquisar métodos confiáveis para inferir PIB 2024-2025.

**Justificativa**: o IBGE postergou para 2027. Há métodos (deflator estadual, taxa de crescimento, ML) que poderiam preencher, mas introduzem erro não quantificável.

**Status**: pendente. Pesquisar em trabalho futuro.

---

## 10. Referências metodológicas

As principais referências que embasam as decisões deste documento:

**SINAN e epidemiologia**:
- Sarti et al. (2016). "Dengue no Brasil: tendências e desafios". *Revista de Saúde Pública*.
- Silva et al. (2020). "Subnotificação de dengue no Brasil". *Cadernos de Saúde Pública*.

**BR-DWGD e clima**:
- Xavier, A.C. et al. (2022). "New improved Brazilian daily weather gridded data (1961-2020)". *International Journal of Climatology*.
- Xavier, A.C. et al. (2024). "Zonal Statistics of Weather Indicators for Brazilian Municipalities from the BR-DWGD Project". Zenodo, DOI 10.5281/zenodo.13906834.

**NASA POWER**:
- Correia et al. (2024). "Avaliação do NASA POWER para o Brasil". *Revista Brasileira de Meteorologia*.

**Hargreaves e ETo**:
- Hargreaves, G.H.; Samani, Z.A. (1985). "Reference crop evapotranspiration from temperature". *Applied Engineering in Agriculture*.
- Allen, R.G. et al. (1998). "Crop evapotranspiration - Guidelines for computing crop water requirements". FAO Irrigation and Drainage Paper 56.
- Jensen, M.E. et al. (1990). "Evapotranspiration and irrigation water requirements". ASCE Manuals and Reports on Engineering Practice 70.
- Pereira, L.S. et al. (2015). "Crop evapotranspiration estimation with FAO56: Past and future". *Agricultural Water Management*.

**IDHM e Gini**:
- PNUD/Ipea/FJP. "Radar IDHM - Nota metodológica". (Documento oficial sobre imputação de dados faltantes.)

**PIB municipal**:
- IBGE. "Produto Interno Bruto dos Municípios 2022-2023". Nota técnica, 19/12/2025.

**Semana epidemiológica**:
- CDC/MMWR. "MMWR Week Fact Sheet". (Definição do calendário CDC.)

---

## 11. Notas de versão

| Versão | Data | Mudanças |
|---|---|---|
| 1.0.1 | 07/12/2026 | D-05 (SIDRA 2002–2021 vs overlap 2010–2021); D-07 (não reivindicar 2025-W53 CDC). |
| 1.0 | 10/11/2026 | Documento inicial, consolidando todas as decisões do pipeline |

Este documento deve ser atualizado quando:
- Uma decisão metodológica for revista
- Uma nova limitação for identificada
- Um novo bug for encontrado e corrigido
- Uma decisão pendente for resolvida
- Uma nova referência for incorporada

Para contexto sobre o estado geral da base, consultar [[00 - ESTADO ATUAL DO DATASET]]. Para descrição das colunas, consultar [[04 - DICIONÁRIO DE DADOS]]. Para o texto do artigo, consultar [[01 - MATERIAIS E MÉTODOS]].