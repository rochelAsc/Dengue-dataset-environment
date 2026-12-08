
**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.1
**Data**: 10 de novembro de 2026
**Status**: vivo. **Único catálogo LIVE de bugs** (`BUG-*`, `R-*`, `A-*`). Última revisão: 07/12/2026.
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Deriva documental (doc↔código / doc↔doc, status open)**: [[../05 - DERIVA DOCUMENTAL]]
**Documento complementar**: [[00 - ESTADO ATUAL DO DATASET]] (visão executiva), [[01 - MATERIAIS E MÉTODOS]] (texto do artigo), [[02 - DECISÕES E LIMITAÇÕES]] (justificativas), [[03 - REPRODUTIBILIDADE]] (guia operacional), [[04 - DICIONÁRIO DE DADOS]] (descrição das colunas), [[06 - DICIONÁRIO DE SCRIPTS]] (fichas dos scripts). Detalhamento narrativo legado: `archive/01XX - DETALHAMENTO DE BUGS.md` (arquivado).

---

## 1. Como usar este documento

Este documento cataloga os bugs encontrados e corrigidos ao longo do pipeline, com IDs estáveis, severidade, status, e — o mais importante — **como re-detectar se voltarem** e **o que fazer se voltarem**.

O catálogo tem três partes:

1. **Bugs corrigidos** (21 entradas, seção 4): bugs efetivamente encontrados e corrigidos. Cada um tem ID estável (`BUG-<ÁREA>-<NÚMERO>`), descrição, causa raiz, impacto, como foi detectado, como re-detectar, e receita de reversão.
2. **Riscos operacionais** (8 entradas, seção 5): não são bugs (o código está correto), mas são condições em que um bug pode ser reintroduzido ou um problema pode aparecer. Cada um tem receita operacional.
3. **Anomalias de dados** (6 entradas, seção 6): não são bugs (os dados estão corretos), mas são valores que podem ser confundidos com bugs por quem herda o projeto. Cada um tem explicação.

Discordâncias **doc↔código** ou **doc↔doc** **não** ficam aqui: ver [[../05 - DERIVA DOCUMENTAL]] (IDs `D-*`, status open até passe código+histórico).

Convenções:

- **ID estável**: `BUG-<ÁREA>-<NÚMERO>`, com áreas `SINAN`, `CLIMA`, `AGREG`, `ENCOD`, `F2`, `F3`. Uma vez atribuído, o ID não muda.
- **Severidade**: `crítica` (perda/corrupção de grandes volumes), `importante` (enviesa análises ou mascara bugs), `menor` (cosmético ou risco operacional pontual).
- **Status**: `corrigido` (código atual não reproduz o bug), `mitigado` (código atual reproduz em condições específicas, mas há proteção operacional), `limitação` (não é bug; é restrição inerente aos dados ou método).
- **Re-detecção**: qual script/query detecta se o bug voltar. Para cada um, há um comando concreto.

---

## 2. Resumo por severidade

| Severidade | Quantidade | IDs |
|---|---|---|
| Crítica | 5 | BUG-SINAN-001, 002, 003; BUG-F2-004; BUG-F3-001 |
| Importante | 11 | BUG-CLIMA-001, 002, 003; BUG-AGREG-001, 002; BUG-F2-002, 003, 005; BUG-F3-002, 003, 004 |
| Menor | 5 | BUG-ENCOD-001; BUG-F2-001, 006, 007, 008 |

**Riscos operacionais**: 8 (seção 5).
**Anomalias de dados**: 6 (seção 6).
**Deriva documental (`D-*`)**: ver [[../05 - DERIVA DOCUMENTAL]] (não catalogada aqui).

---

## 3. Tabela principal

Catálogo completo dos 21 bugs corrigidos. Ordenado por severidade (crítica → importante → menor) e, dentro de cada, por fase do pipeline.

| ID | Título | Severidade | Script afetado | Correção | Fase | Status |
|---|---|---|---|---|---|---|
| BUG-SINAN-001 | `cod_mun` de 6 dígitos não casava com base de 7 | crítica | `harmonizar_sinan.py` | `reconstruir_sinan_v3.py` | Original | corrigido |
| BUG-SINAN-002 | `SEM_NOT` em 3 formatos misturados | crítica | `harmonizar_sinan.py` | `reconstruir_sinan_v3.py` | Original | corrigido |
| BUG-SINAN-003 | Classificação por período perdia 5,7M casos (2000-2013) | crítica | `harmonizar_sinan.py` | `reconstruir_sinan_v3.py` | Original | corrigido |
| BUG-CLIMA-001 | `pr` 100% NaN em 32 municípios | importante | `extrair_clima_brdwgd.R` | `corrigir_pr_faltante_v3_geografico.py` | Original | corrigido |
| BUG-CLIMA-002 | Cobertura climática 2021-2025 ausente | importante | (pipeline original) | `baixar_nasa_power.py` | Original | corrigido |
| BUG-CLIMA-003 | NASA POWER sem ETo | importante | (pipeline original) | Hargreaves (v1 e v2b) | Original | corrigido |
| BUG-AGREG-001 | `sum()` retorna 0 quando todos NaN | importante | `agregar_clima_semanal.py` | `agregar_clima_semanal_v2.py` | Original | corrigido |
| BUG-AGREG-002 | CDC sábado-based gera `sem_epi=0` | importante | `agregar_clima_semanal.py` | `agregar_clima_semanal_v2.py` (Thursday-based) | Original | corrigido |
| BUG-ENCOD-001 | `print()` com `⚠` falha no Windows cp1252 | menor | (pipeline original) | ASCII nos `print()` | Original | corrigido |
| BUG-F2-001 | Shadowing de `sep` em `main()` | menor | `fase2_merge_brdwgd.py` | `delim` em vez de `sep` | Fase 2 | corrigido |
| BUG-F2-002 | `eto_source='nasa_power'` onde `eto_sum=NULL` | importante | `fase2_merge_brdwgd.py` | `CASE` explícito para `missing` | Fase 2 | corrigido |
| BUG-F2-003 | `clima_source` baseado no join, não no valor | importante | `fase2_merge_brdwgd.py` | `d.pr_sum IS NOT NULL` | Fase 2 | corrigido |
| BUG-F2-004 | `lookup_df['date']` como `VARCHAR`, JOIN silencioso | crítica | `fase2_merge_brdwgd.py` | `CAST(l.date AS DATE)` | Fase 2 | corrigido |
| BUG-F2-005 | Sem verificação de unicidade em `brdwgd_weekly` | importante | `fase2_merge_brdwgd.py` | `duplicated().sum() == 0` | Fase 2 | corrigido |
| BUG-F2-006 | `n_dias_tmed_mean` computado e dropado | menor | `fase2_merge_brdwgd.py` | Coluna removida | Fase 2 | corrigido |
| BUG-F2-007 | `OUT_PARQUET` sobrescrito sem aviso | menor | `fase2_merge_brdwgd.py` | `input()` de confirmação | Fase 2 | corrigido |
| BUG-F2-008 | `ORDER BY n` sem `AS n` no `SELECT` | menor | `fase2_merge_brdwgd.py` | `AS n` no `SELECT` | Fase 2 | corrigido |
| BUG-F3-001 | `JOIN` com `d.ano_epi` em vez de `d.ano` | crítica | `fase3_merge_pib.py` | `b.ano_epi = d.ano` | Fase 3 | corrigido |
| BUG-F3-002 | `sanity_*` com `read_parquet('{table}')` | importante | `fase3_merge_pib.py` | `FROM {table}` | Fase 3 | corrigido |
| BUG-F3-003 | `* EXCLUDE` ambíguo em JOIN | importante | `fase3_merge_pib.py` | `b.* EXCLUDE` | Fase 3 | corrigido |
| BUG-F3-004 | `casos_ano` sem filtro de população | menor | `fase3_merge_pib.py` | `populacao_total > 0` | Fase 3 | corrigido |

---

## 4. Fichas detalhadas dos bugs corrigidos

### BUG-SINAN-001 — `cod_mun` de 6 dígitos não casava com base de 7

**ID**: BUG-SINAN-001
**Severidade**: crítica
**Status**: corrigido
**Script afetado**: `harmonizar_sinan.py`
**Correção**: `reconstruir_sinan_v3.py` (função `corrigir_cod_mun`)
**Fase**: pipeline original
**Referências**: 02 §8.1 item 1; 06 ficha de `harmonizar_sinan.py`; 04 §2.1

**Descrição**: O SINAN usa código de município de 6 dígitos (sem dígito verificador) em parte dos anos, e de 7 dígitos em outros. A base analítica usa 7 dígitos. O `harmonizar_sinan.py` fazia `str.zfill(7)`, que transforma `110001` em `0110001` (inválido) em vez de `1100015` (correto).

**Causa raiz**: `zfill(7)` só funciona se o código já tiver 7 dígitos ou se o zero à esquerda for o dígito correto (o que não é o caso para códigos de 6 dígitos do IBGE). O dígito verificador não é zero.

**Impacto**: Municípios com código de 6 dígitos no SINAN ficavam com `cod_mun` inválido, não casavam com nenhuma linha da base, e seus casos eram descartados no merge. Afetava municípios de vários estados.

**Como foi detectado**: O `diagnosticar_cod_mun.py` comparou o conjunto de `cod_mun` do agregado com a lista oficial do IBGE e mostrou dezenas de códigos inválidos de 6 dígitos. O script também mostrou que eram códigos válidos, só com formato errado.

**Como re-detectar se voltar**:

```sql
SELECT count(*) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE LENGTH(CAST(cod_mun AS VARCHAR)) != 7
```

Esperado: `0`. Se retornar > 0, o bug voltou.

Verificação cruzada:

```sql
SELECT count(DISTINCT cod_mun) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
```

Esperado: `5571`. Se retornar menos, há municípios com código inválido (ou ausentes).

**O que fazer se voltar**:

1. Verificar se `reconstruir_sinan_v3.py` foi rodado depois de `harmonizar_sinan.py`. O primeiro corrige o `cod_mun`; o segundo não.
2. Se `reconstruir_sinan_v3.py` foi rodado mas o problema persiste, investigar o `mapa_6_para_7` (construído a partir da lista do IBGE via `requests.get`). Pode ser que a API do IBGE tenha mudado.
3. Rodar `diagnosticar_cod_mun.py` para listar os códigos problemáticos.

---

### BUG-SINAN-002 — `SEM_NOT` em 3 formatos misturados

**ID**: BUG-SINAN-002
**Severidade**: crítica
**Status**: corrigido
**Script afetado**: `harmonizar_sinan.py`
**Correção**: `reconstruir_sinan_v3.py` (função `corrigir_sem_not`)
**Fase**: pipeline original
**Referências**: 02 §8.1 item 2; 06 ficha de `harmonizar_sinan.py`; 01 §4.2

**Descrição**: O campo `SEM_NOT` (semana de notificação) do SINAN aparece em três formatos misturados ao longo dos anos: `YYYYWW` (6 dígitos, ex: `202410`), `WWYYYY` (6 dígitos, ex: `492000`) e `YYWW` (4 dígitos, ex: `0201`). O `harmonizar_sinan.py` fazia `sem.str[:4]` e `sem.str[4:6]`, assumindo **sempre** `YYYYWW`.

**Causa raiz**: O harmonizador foi escrito assumindo formato único. O SINAN mudou o formato ao longo dos anos (o formato `WWYYYY` predomina em 2000-2006; o `YYYYWW` predomina a partir de 2007).

**Impacto**: Para os anos em `WWYYYY`, `ano_epi` recebia a semana como ano (ex: `4920`) e `sem_epi` recebia `00`. Para os anos em `YYWW`, `ano_epi` recebia `0201` e `sem_epi` ficava `NaN`. Esses registros eram filtrados por `mask_ok`, e **~10% dos casos** eram perdidos.

**Como foi detectado**: O `diagnosticar_cod_mun.py` mostrou uma amostra de registros removidos com `ano_epi` inválido (ex: 49, 50) e `sem_not` de 4 dígitos. O `diagnosticar_e_corrigir_sinan.py` mostrou a distribuição de `ano_epi` inválidos por ano.

**Como re-detectar se voltar**:

```sql
SELECT ano_epi, count(*) FROM read_parquet('sinan_semanal_agregado.parquet')
WHERE ano_epi < 1999 OR ano_epi > 2026
GROUP BY ano_epi
```

Esperado: 0 linhas. Se retornar valores absurdos (ex: `4920`, `201`, `49`), o bug voltou.

Verificação de semanas:

```sql
SELECT count(*) FROM read_parquet('sinan_semanal_agregado.parquet')
WHERE sem_epi < 1 OR sem_epi > 53
```

Esperado: `0`.

**O que fazer se voltar**:

1. Rodar `reconstruir_sinan_v3.py` (que tem `corrigir_sem_not`).
2. Se o problema persistir, rodar `diagnosticar_cod_mun.py` para listar os formatos problemáticos.
3. Se o SINAN tiver mudado o formato novamente (novo padrão), atualizar a função `corrigir_sem_not` com o novo formato.

---

### BUG-SINAN-003 — Classificação por período perdia 5,7 milhões de casos (2000-2013)

**ID**: BUG-SINAN-003
**Severidade**: crítica
**Status**: corrigido
**Script afetado**: `harmonizar_sinan.py`
**Correção**: `reconstruir_sinan_v3.py` (função `classificar_por_periodo`)
**Fase**: pipeline original
**Referências**: 02 §8.1 item 3; 01 §4.3; 06 ficha de `harmonizar_sinan.py` e de `reconstruir_sinan_v3.py`

**Descrição**: O `harmonizar_sinan.py` tem a função `classificar_final` que mapeia apenas `10`, `11`, `12`, `13` para "Confirmado" e `5` para "Descartado". Qualquer outro código vira "Ignorado".

**Causa raiz**: O SINAN mudou o dicionário em 2014. Antes de 2014, `classi_fin` (ou `con_classi` em 2000-2006) usava códigos 1-4 para "Confirmado". O harmonizador foi escrito olhando só o dicionário novo.

**Impacto**: **5,7 milhões de casos** de 2000-2013 eram classificados como "Ignorado". A base final tinha 15,9 milhões de casos confirmados em vez de 21.587.091. **Este é o bug de maior impacto do projeto.**

**Como foi detectado**: O `diagnosticar_classificacao.py` mostrou a distribuição de `con_classi` (2000-2006) e `classi_fin` (2007-2013 e 2014+). A saída revelou que os códigos 1-4 apareciam em todos os anos pré-2014 e não estavam mapeados. O total de casos confirmados por ano no agregado era zero para 2000-2013, o que é epidemiologicamente impossível.

**Como re-detectar se voltar**:

```sql
SELECT ano_epi, SUM(casos_confirmados) FROM read_parquet('sinan_semanal_agregado.parquet')
WHERE ano_epi BETWEEN 2000 AND 2013
GROUP BY ano_epi ORDER BY ano_epi
```

Esperado: valores da ordem de centenas de milhares a 1,3 milhão por ano. Se retornar zero ou valores muito baixos (< 100k), o bug voltou.

Verificação do total:

```sql
SELECT SUM(casos_confirmados) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
```

Esperado: `21.587.091`. Se retornar `~15.9 milhões`, o bug voltou (rodou `merge_final.py` sem `reconstruir_sinan_v3.py` antes).

**O que fazer se voltar**:

1. Rodar `reconstruir_sinan_v3.py` (que refaz a classificação com `classificar_por_periodo`).
2. Rodar `merge_final.py` de novo (para refazer a base com o agregado corrigido).
3. Rodar as fases 2, 3 e 2b de novo, se a base já tiver sido promovida.
4. **Nunca deletar o `sinan_semanal_agregado.parquet`**: se ele existir, o `merge_final.py` o reutiliza; se não existir, o `merge_final.py` reconstrói internamente **com o bug** (ver risco R-01, seção 5).

**Nota (versões intermediárias)**: `reconstruir_sinan_correto.py` e `diagnosticar_e_corrigir_sinan.py` corrigem `cod_mun` / `sem_not` mas **não** refazem a classificação por período — usam `classificacao_final` do harmonizado. Rodá-las gera agregado com chaves corretas e `casos_confirmados` zerado em 2000-2013 (falsa impressão de “resolvido”). Ambas estão descartadas; a versão final é `reconstruir_sinan_v3.py`.

---

### BUG-CLIMA-001 — `pr` 100% NaN em 32 municípios

**ID**: BUG-CLIMA-001
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `extrair_clima_brdwgd.R` (via `brclimr`)
**Correção**: `corrigir_pr_faltante_v3_geografico.py`
**Fase**: pipeline original
**Referências**: 02 §8.1 item 4; 01 §4.5; 04 §11.1; 06 ficha de `corrigir_pr_faltante_v3_geografico.py`

**Descrição**: 32 municípios tinham `pr` 100% NaN no BR-DWGD diário. O `brclimr` não retornava `pr` para eles, por razões que não são claras (possivelmente falha na extração de zonal statistics para municípios com geometria complexa ou pequena).

**Causa raiz**: O `brclimr` faz uma chamada HTTP por município/indicador; para alguns municípios, a API retornava vazio ou erro, e o `tryCatch` do `extrair_clima_brdwgd.R` engolia o erro, deixando `pr` como NaN.

**Impacto**: 32 municípios (0,57% do total de registros, 0,002% da população) ficavam com `pr_sum` NaN em todas as semanas do período BR-DWGD (2000-2020), o que impedia análises de correlação chuva × casos para eles.

**Como foi detectado**: O `diagnostico_clima.py` e o `sanity_clima.py` mostraram a distribuição de NaN por município e identificaram os 32 municípios 100% NaN.

**Como re-detectar se voltar**:

```python
import pandas as pd
df = pd.read_parquet('DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet')
na_por_mun = df.groupby('cod_mun')['pr'].apply(lambda x: x.isna().mean())
print((na_por_mun == 1.0).sum())
```

Esperado: `0` (após a imputação). Se retornar `> 0`, o bug voltou (ou a imputação não foi aplicada).

**O que fazer se voltar**:

1. Rodar `corrigir_pr_faltante_v3_geografico.py` (requer o backup `.parquet.bak2`; se não existir, rodar `corrigir_pr_faltante.py` (v1) uma vez para criá-lo, ou copiar manualmente o `.parquet` para `.parquet.bak2`).
2. Se a v3 não rodar porque o `.bak2` não existe, restaurar o `.bak` e rodar v1 → v2 → v3 em sequência.
3. Verificar o `mapa_imputacao_pr.csv` (gerado pela v3) para saber quais municípios foram imputados e de quem.

---

### BUG-CLIMA-002 — Cobertura climática 2021-2025 ausente

**ID**: BUG-CLIMA-002
**Severidade**: importante
**Status**: corrigido
**Script afetado**: pipeline original (não havia fonte para 2021-2025)
**Correção**: `baixar_nasa_power.py` (primeira versão) + `retry_nasa_power.py`
**Fase**: pipeline original
**Referências**: 02 §8.1 item 5; 06 ficha de `baixar_nasa_power.py` e `retry_nasa_power.py`

**Descrição**: O BR-DWGD original cobre apenas 2000-01-01 a 2020-07-31. As semanas 2020-W32 a 2025-W52 ficavam sem dados climáticos.

**Causa raiz**: O `brclimr` não tinha dados para 2020-08 em diante (ou o produto estava truncado nessa data).

**Impacto**: As semanas 2020-W32 a 2025-W52 ficavam com `tmax_mean`, `tmin_mean`, `pr_sum`, `rh_mean`, `rs_mean`, `eto_sum` = NaN. Isso afetava 5,4 anos de análise — incluindo 2024, o ano de maior epidemia da história.

**Como foi detectado**: O `diagnostico_dataset.py` (seção S4-S10) mostrou que as colunas climáticas tinham cobertura 0% ou muito baixa para 2021-2025.

**Como re-detectar se voltar**:

```sql
SELECT ano_epi,
       sum(CASE WHEN tmax_mean IS NOT NULL THEN 1 ELSE 0 END) AS tmax_ok
FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE ano_epi >= 2020
GROUP BY ano_epi ORDER BY ano_epi
```

Esperado: `tmax_ok` alto (> 90% do total) para todos os anos. Se algum ano tiver `tmax_ok` próximo de 0, o bug voltou.

**O que fazer se voltar**:

1. Rodar `baixar_nasa_power.py` (baixa 2020-08-01 a 2025-12-31).
2. Rodar `retry_nasa_power.py` (recupera os que falharam por 429).
3. Rodar `unificar_clima.py` (junta BR-DWGD original + NASA POWER).
4. Rodar `agregar_clima_semanal_v2.py` (agrega em semanas CDC).
5. Rodar `merge_final.py` de novo.

**Nota sobre o 429**: o `baixar_nasa_power.py` original **não** trata 429 (ver risco R-03, seção 5). O `retry_nasa_power.py` trata. Sempre rodar os dois em sequência.

---

### BUG-CLIMA-003 — NASA POWER sem ETo

**ID**: BUG-CLIMA-003
**Severidade**: importante
**Status**: corrigido
**Script afetado**: pipeline original (NASA POWER não fornece ETo)
**Correção**: Hargreaves calibrado (`fase2b_hargreaves.py`, v2)
**Fase**: original + Fase 2b
**Referências**: 02 §8.1 item 6; 01 §7; 04 §4.5; 06 ficha de `fase2b_hargreaves.py`

**Descrição**: O NASA POWER não fornece evapotranspiração de referência (ETo). As colunas `eto_sum` ficavam NaN para 2024-W12 a 2026-W01 (o período coberto pelo NASA POWER).

**Causa raiz**: O produto NASA POWER não inclui ETo; a variável tem que ser estimada por outro método.

**Impacto**: `eto_sum` ficava NaN em 2024-W12 a 2026-W01, incluindo o ano de 2024 (maior epidemia da história). Análises que dependem de ETo nesse período ficavam impossibilitadas.

**Como foi detectado**: O `diagnostico_dataset.py` (seção S10) mostrou que `eto_sum` era NaN para 2024-2025. O `verificar_pos_promocao.py` documentou a expectativa (`null_eto ~7%`, equivalente a 529k / 7.6M).

**Como re-detectar se voltar**:

```sql
SELECT count(*) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE eto_source = 'missing_2024_2025' AND eto_sum IS NULL
```

Esperado: `0` (após Fase 2b). Se retornar > 0, o bug voltou (a Fase 2b não rodou ou falhou).

**O que fazer se voltar**:

1. Rodar `fase2b_hargreaves.py` (na base pós-Fase 3, com 80 colunas).
2. Verificar a saída: R² raw > 0.40, `b` entre 0.5 e 1.5, R² out-of-sample > 0.60. Se algum check falhar, investigar (pode ser bug de unidade).
3. Se quiser aplicar mesmo com R² out-of-sample < 0.60, usar `--force` (mas documentar a decisão).

---

### BUG-AGREG-001 — `sum()` retorna 0 quando todos NaN

**ID**: BUG-AGREG-001
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `agregar_clima_semanal.py` (v1)
**Correção**: `agregar_clima_semanal_v2.py` (função `soma_com_nan`)
**Fase**: pipeline original
**Referências**: 02 §8.1 item 7; 06 ficha de `agregar_clima_semanal_v2.py` (e ficha curta de `agregar_clima_semanal.py`)

**Descrição**: A v1 do `agregar_clima_semanal.py` usava `pr_sum=("pr", "sum")` no `groupby.agg`. O pandas, por padrão, retorna 0 para `sum()` de uma série toda NaN (não NaN).

**Causa raiz**: O comportamento padrão do pandas para `sum()` é tratar NaN como 0. Para variáveis extensivas (chuva, ETo), isso é errado: uma semana sem dado não é uma semana com 0 mm de chuva.

**Impacto**: Semanas em que o BR-DWGD (ou o NASA POWER) não tinha dado ficavam com `pr_sum=0` em vez de NaN. Na análise, essas semanas entravam como "seca" em vez de "dado ausente", enviesando a correlação chuva × casos.

**Como foi detectado**: O `sanity_clima.py` mostrou que algumas semanas tinham `pr_sum=0` com `n_dias_pr=0` (todos os dias NaN). A combinação é impossível: se não há dia com dado, a soma não pode ser 0.

**Como re-detectar se voltar**:

```sql
SELECT count(*) FROM read_parquet('DATASET CLIMA/parquets/dados_clima_semanal.parquet')
WHERE n_dias_pr = 0 AND pr_sum IS NOT NULL AND pr_sum != 0
```

Esperado: `0`. Se retornar > 0, o bug voltou.

Verificação inversa:

```sql
SELECT count(*) FROM read_parquet('DATASET CLIMA/parquets/dados_clima_semanal.parquet')
WHERE n_dias_pr = 0 AND pr_sum IS NULL
```

Esperado: igual ao número de semanas sem `pr` (deve ser > 0; é o comportamento correto).

**O que fazer se voltar**:

1. Rodar `agregar_clima_semanal_v2.py` (que usa `soma_com_nan`).
2. **Nunca** rodar `agregar_clima_semanal.py` (v1) — ela sobrescreve o resultado da v2 (reintroduz também BUG-AGREG-002).
3. Rodar `unificar_clima.py` de novo (se o diário mudou) e depois a v2.

---

### BUG-AGREG-002 — CDC sábado-based gera `sem_epi=0`

**ID**: BUG-AGREG-002
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `agregar_clima_semanal.py` (v1)
**Correção**: `agregar_clima_semanal_v2.py` (`cdc_epiweek` Thursday-based + `validar_cdc`)
**Fase**: pipeline original
**Referências**: 06 fichas curtas de `agregar_clima_semanal.py` / ficha de `_v2`; R-05; archive `01XX` §2.2

**Descrição**: A v1 calculava a semana epidemiológica com base no sábado que encerra a semana. A regra CDC/MMWR usa a quinta-feira como dia de referência. A v1 gerava `sem_epi=0` em datas de transição (ex.: 2000-01-01, sábado, pertence à semana 52 de 1999).

**Causa raiz**: Implementação CDC sábado-based em vez de Thursday-based.

**Impacto**: Registros com `sem_epi=0` não casavam com o SINAN (semanas 1–53) e eram filtrados. Período de transição ficava desalinhado entre clima e casos.

**Como foi detectado**: `validar_cdc` da v2 (9 datas de referência, assert `(sem == 0).sum() == 0`). A v1 não tinha esse teste.

**Como re-detectar se voltar**: Rodar a validação CDC da v2; ou procurar `sem_epi = 0` no Parquet semanal de clima. Esperado: 0.

**O que fazer se voltar**: Rodar `agregar_clima_semanal_v2.py`. Nunca a v1 (ver R-05).

---

### BUG-ENCOD-001 — `print()` com `⚠` falha no Windows cp1252

**ID**: BUG-ENCOD-001
**Severidade**: menor
**Status**: corrigido
**Script afetado**: pipeline original (vários scripts)
**Correção**: ASCII nos `print()` (sem emojis nem acentos)
**Fase**: pipeline original
**Referências**: 02 §8.1 item 8; 03 §8.1

**Descrição**: No Windows, o PowerShell usa `cp1252` por padrão. Alguns caracteres (ex: `⚠`, `✓`, `✗`) não existem nesse code page, e o `print()` falha com `UnicodeEncodeError`.

**Causa raiz**: O code page padrão do Windows PowerShell não é UTF-8.

**Impacto**: Os scripts que imprimiam `⚠` (ou outros caracteres não-ASCII) falhavam no meio da execução, deixando arquivos parciais ou bases inconsistentes. Os scripts que não falhavam imprimiam caracteres corrompidos (`?`).

**Como foi detectado**: Execução real no Windows; o traceback mostrou `UnicodeEncodeError: 'charmap' codec can't encode character '\u26a0'`.

**Como re-detectar se voltar**:

Rodar qualquer script e verificar se aparece `UnicodeEncodeError` no terminal. Alternativa: buscar por caracteres não-ASCII nos `print()`:

```powershell
Select-String -Path *.py -Pattern '[^\x00-\x7F]' | Select-Object Filename, LineNumber
```

Esperado: apenas linhas de comentário (não `print()`). Se aparecer `print()` com caractere não-ASCII, o bug pode voltar.

**O que fazer se voltar**:

1. Rodar `chcp 65001` antes de executar (muda o code page para UTF-8).
2. Melhor: substituir o caractere não-ASCII por ASCII (ex: `⚠` → `[AVISO]`, `✓` → `[OK]`, `✗` → `[ERRO]`).
3. Alternativa: configurar `PYTHONIOENCODING=utf-8` no ambiente.

---

### BUG-F2-001 — Shadowing de `sep` em `main()`

**ID**: BUG-F2-001
**Severidade**: menor
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py`
**Correção**: renomear variável local de `sep` para `delim`
**Fase**: Fase 2
**Referências**: 02 §8.2 item 1

**Descrição**: A variável local `sep` (usada para separadores) colidia com uma função/import de mesmo nome, causando `UnboundLocalError`.

**Causa raiz**: Python trata a variável local como referência antes da atribuição, e o `sep` global (função ou import) era sombreado.

**Impacto**: O script falhava ao rodar `main()`, impedindo a Fase 2. Bloqueante.

**Como foi detectado**: Erro de execução do Python (`UnboundLocalError: cannot access local variable 'sep' where it is not associated with a value`).

**Como re-detectar se voltar**: Rodar `fase2_merge_brdwgd.py`. Se falhar com `UnboundLocalError`, o bug voltou.

**O que fazer se voltar**: Renomear a variável local para `delim`.

---

### BUG-F2-002 — `eto_source='nasa_power'` onde `eto_sum=NULL`

**ID**: BUG-F2-002
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.1)
**Correção**: `CASE` explícito para `missing_2024_2025` e `missing_brdwgd_gap` (v2.2)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 2; 06 ficha de `fase2_merge_brdwgd.py`; 00 §3.2

**Descrição**: Na v2.1, a flag `eto_source` recebia `'nasa_power'` para células com `eto_sum IS NULL` que não eram explicitamente `missing_*`. O NASA POWER não fornece ETo, então a flag mentia.

**Causa raiz**: A lógica de `CASE` não cobria todos os casos. Células que não se encaixavam em nenhum CASE ficavam com o default.

**Impacto**: 7.083 células com `eto_source='nasa_power'` mas `eto_sum=NULL`. A Fase 2b (Hargreaves) não sabia quais células preencher. A distribuição de `eto_source` ficava inconsistente.

**Como foi detectado**: O `investigar_unknown.py` cruzou `eto_source='unknown'` (ou `'nasa_power'` com `eto_sum=NULL`) com `cod_mun` e `sem_epi` e revelou que eram os 6 municípios sem BR-DWGD + 2023-W53.

**Como re-detectar se voltar**:

```sql
SELECT eto_source, count(*), sum(CASE WHEN eto_sum IS NULL THEN 1 ELSE 0 END) AS n_null
FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
GROUP BY eto_source
```

Esperado:
- `nasa_power`: **não deve aparecer** (NASA não fornece ETo; células sem ETo são `missing_*` ou `hargreaves_calibrado`)
- `missing_2024_2025`: `n_null = n` (100% NULL)
- `missing_brdwgd_gap`: `n_null = n` (100% NULL)
- `hargreaves_calibrado`: `n_null = 0`
- `brdwgd_zenodo`: `n_null = 0`
- `brdwgd_original`: `n_null ~0.8%` (gap herdado)

Se `nasa_power` aparecer com `n_null > 0`, o bug voltou.

**O que fazer se voltar**: Rodar `fase2_merge_brdwgd.py` (v2.2), que separa `missing_2024_2025` de `missing_brdwgd_gap` e nunca usa `'nasa_power'` como `eto_source`.

**Nota (validate + `unknown`)**: Na v2.1 a flag aparecia também como `'unknown'` (~7.083 células: 6 muns sem BR-DWGD + 2023-W53). A `validate()` da v2.1 imprimia a distribuição mas **não** tratava `'unknown'` como erro — o script podia “passar” e promover `_v2` com o bug. A v2.2 adiciona checagem `n_unknown > 0` → erro. (Detalhe narrativo fundido do archive `01XX` §§2.4–2.5.)

---

### BUG-F2-003 — `clima_source` baseado no join, não no valor

**ID**: BUG-F2-003
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.1)
**Correção**: `d.pr_sum IS NOT NULL` (v2.2)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 3; 06 ficha de `fase2_merge_brdwgd.py`; 04 §9.1

**Descrição**: A flag `clima_source` era derivada de "o join com o Zenodo funcionou" (ou seja, "a linha existe no join"), não de "o valor real (`pr_sum`) está presente". Células com BR-DWGD Zenodo mas `pr_sum = NULL` (dado parcial) eram classificadas como `brdwgd_zenodo`, mesmo com `pr_sum` ausente.

**Causa raiz**: A flag olhava para a existência do join, não para o conteúdo da célula.

**Impacto**: Células com BR-DWGD "disponível" mas `pr_sum` ausente eram classificadas como `brdwgd_zenodo`. A flag mentia sobre a origem do valor. Análises que filtravam por `clima_source='brdwgd_zenodo'` incluíam células com `pr_sum=NULL`, distorcendo a cobertura.

**Como foi detectado**: O `investigar_unknown.py` (seção S5) mostrou 378 células com `clima_source='nasa_power'` dentro do gap BR-DWGD, o que é suspeito (o gap é justamente onde o BR-DWGD deveria cobrir).

**Como re-detectar se voltar**:

```sql
SELECT clima_source, count(*),
       sum(CASE WHEN pr_sum IS NULL THEN 1 ELSE 0 END) AS n_null
FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
GROUP BY clima_source
```

Esperado:
- `brdwgd_original`: `n_null` próximo de 0 (gap de 0,5%)
- `brdwgd_zenodo`: `n_null = 0` (BR-DWGD Zenodo tem `pr_sum` para todas as células que cobre)
- `nasa_power`: `n_null` próximo de 0 (NASA tem `pr` para todas as células que cobre)

Se `brdwgd_zenodo` tiver `n_null > 0`, o bug voltou.

**O que fazer se voltar**: Rodar `fase2_merge_brdwgd.py` (v2.2), que usa `WHEN d.pr_sum IS NOT NULL THEN 'brdwgd_zenodo'`.

---

### BUG-F2-004 — `lookup_df['date']` como `VARCHAR`, JOIN silencioso

**ID**: BUG-F2-004
**Severidade**: crítica
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.0)
**Correção**: `CAST(l.date AS DATE)` no JOIN (v2.1+)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 4

**Descrição**: A coluna `date` do `epi_lookup` (DataFrame pandas) era registrada no DuckDB como `VARCHAR` (porque pandas `object`), enquanto o `date` do Parquet BR-DWGD era `DATE`. O JOIN `d.date = l.date` comparava `DATE` com `VARCHAR` e **silenciosamente** retornava 0 linhas.

**Causa raiz**: DuckDB trata `object` do pandas como `VARCHAR`. A comparação de `DATE` com `VARCHAR` não é erro, mas é sempre falsa.

**Impacto**: O JOIN da agregação semanal retornava **0 linhas** para os 5.565 municípios, e o `brdwgd_weekly` era vazio. O `merge_with_base` fazia `LEFT JOIN` com `brdwgd_weekly` vazio, resultando em `clima_source='nasa_power'` para todas as células, mesmo as cobertas pelo Zenodo. O merge parecia funcionar (row count batia), mas o BR-DWGD Zenodo não era usado.

**Como foi detectado**: O `investigar_unknown.py` mostrou que todas as células do gap (2020-W32 a 2024-W11) tinham `clima_source='nasa_power'`, o que contradiz a expectativa (deveriam ser `brdwgd_zenodo`). Investigação do SQL revelou o `VARCHAR` vs `DATE`.

**Como re-detectar se voltar**:

```sql
SELECT count(*) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE clima_source = 'brdwgd_zenodo'
```

Esperado: `1.051.407` (todas as células do gap). Se retornar `0`, o bug voltou.

Verificação inversa:

```sql
SELECT count(*) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE clima_source = 'nasa_power'
  AND (ano_epi > 2020 OR (ano_epi = 2020 AND sem_epi >= 32))
  AND (ano_epi < 2024 OR (ano_epi = 2024 AND sem_epi <= 11))
```

Esperado: valor pequeno (~12.000, só os 8 municípios sem BR-DWGD). Se retornar ~1.000.000, o bug voltou.

**O que fazer se voltar**:

1. Rodar `fase2_merge_brdwgd.py` (v2.2), que usa `CAST(l.date AS DATE)` no JOIN.
2. Se o problema persistir, verificar o tipo de `lookup_df['date']` no `build_date_lookup()`: deve ser `datetime64[ns]` (o script faz `pd.to_datetime`).
3. Rodar `investigar_unknown.py` para confirmar que a distribuição de `clima_source` está correta.

---

### BUG-F2-005 — Sem verificação de unicidade em `brdwgd_weekly`

**ID**: BUG-F2-005
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.0)
**Correção**: verificação `duplicated().sum() == 0` com `sys.exit(1)` em caso de duplicata (v2.1+)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 5

**Descrição**: O `brdwgd_weekly` (agregação dos 6 Parquets do Zenodo) não tinha verificação de unicidade em `(cod_mun, ano_epi, sem_epi)`. Se houvesse duplicata (por bug de agregação, dado corrompido ou sobreposição entre Parquets), o `LEFT JOIN` multiplicava as linhas no `merge_with_base`, inflando o row count.

**Causa raiz**: O código assumia que a agregação sempre produzia chaves únicas, mas não verificava.

**Impacto**: Se houvesse duplicata, o row count final não seria 7.604.415 (seria maior), e o `merge_with_base` detectaria (com aviso). Mas o aviso não impedia o merge; a base seria promovida com row count inflado. **Não há evidência de que tenha acontecido na prática.**

**Como foi detectado**: Análise estática do código, ao revisar o `aggregate_brdwgd()`.

**Como re-detectar se voltar**:

```sql
SELECT cod_mun, ano_epi, sem_epi, count(*) AS n
FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
GROUP BY cod_mun, ano_epi, sem_epi
HAVING n > 1
LIMIT 10
```

Esperado: 0 linhas (a base tem chave única). Se retornar qualquer linha, o bug voltou.

Verificação do row count:

```sql
SELECT count(*) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
```

Esperado: `7.604.415`. Se for maior, há duplicatas.

**O que fazer se voltar**:

1. Rodar `fase2_merge_brdwgd.py` (v2.2), que tem a verificação.
2. Se a verificação disparar (`[ERRO FATAL] N duplicatas`), investigar o `aggregate_brdwgd`: pode ser bug nos Parquets do Zenodo (dado corrompido) ou bug na agregação.
3. Se o row count inflado já foi promovido, restaurar do backup `_v1_backup` e rodar a Fase 2 de novo.

---

### BUG-F2-006 — `n_dias_tmed_mean` computado e dropado

**ID**: BUG-F2-006
**Severidade**: menor
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.0)
**Correção**: coluna removida da agregação (v2.1+)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 6

**Descrição**: O `aggregate_brdwgd()` computava `n_dias_tmed_mean` (contagem de dias com `tmed_mean` válido), mas depois dropava a coluna. A coluna era computada e descartada, sem uso.

**Causa raiz**: A coluna era um resquício de versão anterior, mantida na agregação mas removida no drop final.

**Impacto**: Nenhum impacto funcional. Apenas desperdício de CPU e memória. O código era confuso (computava algo que não usava).

**Como foi detectado**: Análise estática do código.

**Como re-detectar se voltar**: Procurar `n_dias_tmed_mean` no `aggregate_brdwgd()` e verificar se é dropado depois. Se aparecer, o resquício voltou.

**O que fazer se voltar**: Remover da agregação.

---

### BUG-F2-007 — `OUT_PARQUET` sobrescrito sem aviso

**ID**: BUG-F2-007
**Severidade**: menor
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.0)
**Correção**: prompt `input("Sobrescrever? [s/N]:")` antes do `COPY` (v2.1+)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 7; 06 ficha de `fase2_merge_brdwgd.py`

**Descrição**: O `fase2_merge_brdwgd.py` v2.0 sobrescrevia `_v2.parquet` sem pedir confirmação. Se o usuário rodasse duas vezes, a segunda sobrescrevia a primeira sem aviso.

**Causa raiz**: Ausência de prompt.

**Impacto**: Risco operacional. Se o usuário rodasse a Fase 2 com uma base errada por engano, sobrescrevia o resultado bom sem chance de cancelar.

**Como foi detectado**: Análise estática do código.

**Como re-detectar se voltar**: Verificar se `fase2_merge_brdwgd.py` tem `input("Sobrescrever? [s/N]:")` antes do `COPY`. Se não tiver, o bug voltou.

**O que fazer se voltar**: Adicionar o prompt (ou usar `--dry-run` para simular sem gravar).

**Nota**: `fase2b_hargreaves.py` **não tem** esse prompt no código atual; handoff discorda — deriva **open** D-01 em [[../05 - DERIVA DOCUMENTAL]] (também R-07).

---

### BUG-F2-008 — `ORDER BY n` sem `AS n` no `SELECT`

**ID**: BUG-F2-008
**Severidade**: menor
**Status**: corrigido
**Script afetado**: `fase2_merge_brdwgd.py` (v2.0)
**Correção**: `AS n` no `SELECT` (v2.1+)
**Fase**: Fase 2
**Referências**: 02 §8.2 item 8

**Descrição**: Algumas queries de diagnóstico usavam `SELECT count(*) ... GROUP BY ... ORDER BY n DESC` sem `AS n` no `SELECT`. O DuckDB não reconhecia `n` como alias.

**Causa raiz**: O alias `n` não era declarado no `SELECT`; o `ORDER BY n` falhava.

**Impacto**: As queries de diagnóstico falhavam com erro de binder. Não afetava o merge em si, só a saída de validação.

**Como foi detectado**: Erro de execução do DuckDB (`BinderException: Referenced column "n" not found in FROM clause`).

**Como re-detectar se voltar**: Rodar a seção `validate()` do `fase2_merge_brdwgd.py`. Se aparecer `BinderException`, o bug voltou.

**O que fazer se voltar**: Adicionar `AS n` no `SELECT` (ex: `SELECT eto_source, count(*) AS n FROM ... GROUP BY eto_source ORDER BY n DESC`).

---

### BUG-F3-001 — `JOIN` com `d.ano_epi` em vez de `d.ano`

**ID**: BUG-F3-001
**Severidade**: crítica
**Status**: corrigido
**Script afetado**: `fase3_merge_pib.py` (v1)
**Correção**: `b.ano_epi = d.ano` (v2, Fix 1)
**Fase**: Fase 3
**Referências**: 02 §8.3 item 1; 06 ficha de `fase3_merge_pib.py`; 04 §6.2

**Descrição**: O `LEFT JOIN` do PIB 2022-2023 usava `b.ano_epi = d.ano_epi`. Mas o `pib_2022_2023.parquet` tem coluna `ano`, não `ano_epi`. O `JOIN` falhava silenciosamente (ou com erro de "column not found").

**Causa raiz**: O autor assumiu que o Parquet do PIB seguia o mesmo schema da base (com `ano_epi`). O `fase1_pib_2022_2023.py` salva com `ano` (não `ano_epi`), porque o PIB é anual e não tem semana.

**Impacto**: `d.pib_mil_reais` era sempre NULL, e `COALESCE(d.pib_mil_reais, b.pib_mil_reais)` mantinha o PIB antigo (de SIDRA). Para 2022-2023, `pib_mil_reais` era o valor de 2021, e `pib_per_capita` era calculado com PIB de 2021 e população de 2022/2023. **52 células ficaram com `pib_per_capita` absurdo** (não <= 0 como eu tinha dito antes; ver Anomalia A-01, seção 6).

**Como foi detectado**: O `investigar_pib_zero.py` cruzou `pib_per_capita <= 0` com `pib_mil_reais` e `pib_source` e mostrou que as células afetadas tinham `pib_source='sidra_5938'` (PIB antigo) mesmo em 2022-2023 (que deveria ser `ibge_2022_2023`).

**Como re-detectar se voltar**:

```sql
SELECT pib_source, count(*) FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE ano_epi IN (2022, 2023)
GROUP BY pib_source
```

Esperado:
- `ibge_2022_2023`: `584.850`
- `sidra_5938`: `0` (2022-2023 deve ser todo do IBGE)

Se `sidra_5938` aparecer em 2022-2023 com `count > 0`, o bug voltou.

Verificação de PIB:

```sql
SELECT cod_mun, ano_epi, pib_mil_reais FROM read_parquet('base_analitica_dengue_2000_2025.parquet')
WHERE cod_mun = '3550308' AND ano_epi IN (2022, 2023)
LIMIT 2
```

Esperado: valores de PIB de 2022-2023 (não de 2021).

**O que fazer se voltar**:

1. Rodar `fase3_merge_pib.py` (v2), que usa `b.ano_epi = d.ano`.
2. Se o problema persistir, verificar o schema de `pib_2022_2023.parquet` (`DESCRIBE SELECT * FROM read_parquet(...)`).
3. Rodar `investigar_pib_zero.py` para confirmar que `pib_per_capita` está consistente.

---

### BUG-F3-002 — `sanity_*` com `read_parquet('{table}')` em vez de `FROM {table}`

**ID**: BUG-F3-002
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `fase3_merge_pib.py` (v1)
**Correção**: `FROM {table}` (v2, Fix 2)
**Fase**: Fase 3
**Referências**: 02 §8.3 item 2; 06 ficha de `fase3_merge_pib.py`

**Descrição**: As funções `sanity_incidencia` e `sanity_regional` usavam `FROM read_parquet('{table}')` em vez de `FROM {table}`. O `{table}` é `"base_v3"`, que é uma **tabela temporária** criada pelo `merge_pib()`, não um arquivo.

**Causa raiz**: O autor copiou o padrão de outras queries (que leem Parquets) sem perceber que `base_v3` é uma tabela.

**Impacto**: As queries de sanity liam o **Parquet antigo** (a v1) em vez da `base_v3` recém-criada. Os números de incidência e gradiente regional eram os da v1, mascarando o bug BUG-F3-001. O script "passava" no sanity mesmo com a v3 errada.

**Como foi detectado**: Ao revisar os resultados do `sanity_incidencia`, os números eram idênticos aos da v1, o que é suspeito (a Fase 3 deveria mudar algo).

**Como re-detectar se voltar**:

Rodar `fase3_merge_pib.py` e comparar a saída de `sanity_incidencia` com a saída do `validacao_v3.py` (que lê a base principal). Se forem idênticas **após** a Fase 3, o sanity está lendo o arquivo errado.

**O que fazer se voltar**: Rodar `fase3_merge_pib.py` (v2), que usa `FROM {table}`. Verificar a assinatura das funções `sanity_*`: devem receber `table_name` (string) e usar `FROM {table_name}`.

---

### BUG-F3-003 — `* EXCLUDE` ambíguo em JOIN

**ID**: BUG-F3-003
**Severidade**: importante
**Status**: corrigido
**Script afetado**: `fase3_merge_pib.py` (v1)
**Correção**: `b.* EXCLUDE` (v2, Fix 3)
**Fase**: Fase 3
**Referências**: 02 §8.3 item 3; 06 ficha de `fase3_merge_pib.py`

**Descrição**: A query usava `* EXCLUDE (pib_mil_reais, pib_per_capita)` no `SELECT` do `LEFT JOIN`. Como o `pib_2223` também tem `pib_mil_reais`, o DuckDB ficava ambíguo sobre qual `pib_mil_reais` excluir (o da base ou o do PIB).

**Causa raiz**: O `SELECT *` com `EXCLUDE` no contexto de um `JOIN` não especifica de qual tabela vem cada coluna.

**Impacto**: A query falhava com "ambiguous column" ou pior: excluía a coluna errada, deixando `pib_mil_reais` duplicado no resultado (uma vez da base, uma vez do PIB).

**Como foi detectado**: Erro de execução do DuckDB ao rodar o `merge_pib()`.

**Como re-detectar se voltar**: Rodar `fase3_merge_pib.py`. Se falhar com "ambiguous column", o bug voltou.

**O que fazer se voltar**: Rodar `fase3_merge_pib.py` (v2), que usa `b.* EXCLUDE`.

---

### BUG-F3-004 — `casos_ano` sem filtro de população

**ID**: BUG-F3-004
**Severidade**: menor
**Status**: corrigido
**Script afetado**: `fase3_merge_pib.py` (v1)
**Correção**: `populacao_total > 0` no `casos_ano` (v2, Fix 4)
**Fase**: Fase 3
**Referências**: 02 §8.3 item 4; 06 ficha de `fase3_merge_pib.py`

**Descrição**: No `sanity_incidencia`, a CTE `casos_ano` somava `casos_confirmados` de todos os municípios, **sem** filtrar `populacao_total > 0`. Mas a CTE `pop_ano` filtrava. O `JOIN` entre as duas usava `ano_epi`, mas os conjuntos de municípios eram diferentes.

**Causa raiz**: O filtro foi aplicado só na população, não nos casos.

**Impacto**: A incidência nacional por ano incluía casos de municípios sem população (1999-W52, 2026-W01, ou muns sem pop no ano), inflando levemente a incidência. A diferença é pequena, mas é um erro metodológico.

**Como foi detectado**: Comparação com os valores de referência (2013 ~590, 2015 ~650, etc.); a diferença era pequena mas sistemática.

**Como re-detectar se voltar**: Rodar `fase3_merge_pib.py` e comparar `sanity_incidencia` com a saída do `validacao_v3.py`. Se a incidência for ligeiramente maior na Fase 3, o bug pode ter voltado.

**O que fazer se voltar**: Rodar `fase3_merge_pib.py` (v2), que adiciona `populacao_total > 0` no `casos_ano`.

---

## 5. Riscos operacionais

Riscos **não são bugs** (o código está correto no estado atual), mas são condições em que um bug pode ser reintroduzido ou um problema pode aparecer. Cada risco tem uma receita operacional.

### R-01 — `merge_final.py` reconstrói o agregado SINAN com o bug BUG-SINAN-003

**Descrição**: O `merge_final.py` tem uma função `agregar_sinan()` que, se o `sinan_semanal_agregado.parquet` **não existir**, reconstrói o agregado a partir do harmonizado usando `classificacao_final` (a coluna bugada do harmonizador).

**Condição de disparo**: Deletar o `sinan_semanal_agregado.parquet` (ou rodar `merge_final.py` em máquina limpa).

**Impacto**: Se o agregado for reconstruído, os 5,7 milhões de casos de 2000-2013 voltam a ser perdidos (BUG-SINAN-003).

**Receita operacional**:
1. **Sempre rodar `reconstruir_sinan_v3.py` antes de `merge_final.py`**.
2. **Nunca deletar o `sinan_semanal_agregado.parquet`**.
3. Se for deletado, rodar `reconstruir_sinan_v3.py` antes de `merge_final.py`.

**Detecção**: O `verificar_pos_promocao.py` (seção 4) detectaria o total de casos != 21.587.091. Mas só **depois** da promoção.

---

### R-02 — `backfill_clima_faltantes.py` não é idempotente

**Descrição**: O `backfill_clima_faltantes.py` replica as linhas da mãe para os 6 municípios filhos, sem checar se o filho já tem linhas. Se rodar duas vezes, duplica as linhas.

**Condição de disparo**: Rodar o script duas vezes sem restaurar o backup.

**Impacto**: As linhas dos 6 municípios aparecem 2x por data. O `unificar_clima.py` propaga as duplicatas, e o `agregar_clima_semanal_v2.py` pode somar duas vezes.

**Receita operacional**:
1. O script cria backup `.parquet.bak` na primeira execução.
2. Antes de rodar de novo, restaurar do `.bak`.
3. **Não rodar duas vezes sem restaurar**.

**Detecção**:

```sql
SELECT cod_mun, count(*) FROM read_parquet('DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet')
WHERE cod_mun IN ('1504752', '4212650', '4220000', '4314548', '5006275', '5101837')
GROUP BY cod_mun
```

Esperado: cada um com o mesmo número de linhas que os demais municípios. Se algum tiver 2x, o backfill foi rodado duas vezes.

---

### R-03 — `baixar_nasa_power.py` sem tratamento de 429

**Descrição**: O `baixar_nasa_power.py` faz `raise_for_status()` sem tratar 429 (Too Many Requests). Com 10 workers e sem `time.sleep` entre requisições, a NASA POWER responde com 429 frequentemente.

**Condição de disparo**: Rodar `baixar_nasa_power.py` (sozinho).

**Impacto**: ~700-1.000 municípios falham na primeira passada. O Parquet final fica incompleto.

**Receita operacional**:
1. **Sempre rodar `retry_nasa_power.py` depois de `baixar_nasa_power.py`** (o retry trata 429, usa 4 workers, `SLEEP_PER_WORKER=8`, e `RETRY=5`).
2. Verificar a saída do retry: "Falhas finais: N". Se N > 0, investigar.

**Detecção**: O `sanity_clima.py` (seção 4) mostra `% de NaN` por município. Se > 5% dos municípios tiverem 100% NaN em `pr`, o `baixar_nasa_power.py` falhou em muitos.

---

### R-04 — `corrigir_pr_faltante_v3` depende do backup `.bak2`

**Descrição**: A v3 do `corrigir_pr_faltante` restaura do backup `.parquet.bak2` antes de imputar. Se o `.bak2` não existir, o script aborta.

**Condição de disparo**: Rodar em máquina limpa, sem o `.bak2`.

**Impacto**: O script aborta. A imputação não é aplicada.

**Receita operacional**:
1. Rodar `corrigir_pr_faltante.py` (v1) uma vez para criar o `.bak2`, **ou** copiar manualmente o `.parquet` para `.parquet.bak2`.
2. **Manter o `.bak2`** até o artigo ser publicado.

**Detecção**: `if not BACKUP.exists(): print("✗ Backup não encontrado"); return`.

---

### R-05 — `agregar_clima_semanal.py` (v1) sobrescreve o resultado da v2

**Descrição**: A v1 e a v2 do `agregar_clima_semanal` têm o mesmo nome de arquivo de saída (`dados_clima_semanal.parquet`). Rodar a v1 sobrescreve o resultado da v2.

**Condição de disparo**: Rodar `agregar_clima_semanal.py` (v1) por engano.

**Impacto**: Reintroduz BUG-AGREG-001 e BUG-AGREG-002 (CDC sábado-based).

**Receita operacional**:
1. **Nunca rodar a v1**. A v1 está descartada.
2. Se rodar por engano, rodar a v2 de novo (sobrescreve).
3. Rodar `sanity_clima.py` para confirmar que a v2 foi aplicada.

**Detecção**: O `sanity_clima.py` (seção 13) imprime "pr_sum semanal com X% de zeros". Se for > 15%, a v1 pode ter sido rodada.

---

### R-06 — `extrair_clima_brdwgd.R` carrega todos os lotes em memória

**Descrição**: A consolidação final do `extrair_clima_brdwgd.R` usa `map_dfr(lotes, read_parquet)`, que carrega todos os lotes em memória. Em máquinas de 4 GB, pode falhar.

**Condição de disparo**: Rodar em máquina com < 8 GB de RAM.

**Impacto**: A consolidação final falha com erro de memória. Os lotes ficam no disco, mas o `dados_clima_brdwgd_diario.parquet` não é gerado.

**Receita operacional**:
1. Usar máquina com 8 GB+ de RAM.
2. Alternativa: modificar a consolidação para usar `arrow::open_dataset` + `write_parquet` streaming (não implementado).

**Detecção**: O R imprime `cannot allocate vector of size N Mb` ou similar.

---

### R-07 — `fase2b_hargreaves.py` não tem prompt de confirmação

**Descrição**: O `fase2b_hargreaves.py` sobrescreve `_v4.parquet` **sem pedir confirmação** no código atual (o handoff afirma que pede — ver deriva D-01 em [[../05 - DERIVA DOCUMENTAL]], status open).

**Condição de disparo**: Rodar sem `--dry-run`.

**Impacto**: Sobrescreve o `_v4.parquet` existente sem aviso. Se o `_v4` for o bom e o novo for ruim (R² baixo, por exemplo), o bom é perdido.

**Receita operacional**:
1. **Sempre rodar `--dry-run` primeiro**.
2. **Fazer backup do `_v4` existente** antes de rodar (ou usar `--dry-run` para validar).
3. Verificar R², MAPE, bias antes de aplicar.

**Detecção**: Comparar a saída do `--dry-run` com a do run real. Se divergirem, investigar.

---

### R-08 — `processar_populacao.py` `groupby.sum()` transforma NaN em 0

**Descrição**: O `processar_populacao.py` faz `base.groupby(["cod_mun", "ano"])["pop"].sum()`. Se um município tem todos os valores NaN em um ano, o `sum()` retorna 0, não NaN.

**Condição de disparo**: Município/ano sem população válida na fonte.

**Impacto**: `populacao_total = 0` em vez de NaN. O `merge_final.py` só calcula `incidencia_100k` com `populacao_total > 0`, então incidência fica NaN (mitigado). A semântica residual é “ausente = 0”, não “desconhecida = NaN”.

**Receita operacional**:
1. Não tratar `populacao_total = 0` como população real sem checar a fonte.
2. Em análises, filtrar `populacao_total > 0` (já é o padrão do merge).
3. Correção de código possível (`min_count=1`) — **não** aplicada neste passe documental.

**Detecção**: Contar `(populacao_total == 0)` vs `IS NULL` na base; cruzar com anos extremos / muns sem pop.

**Referência**: archive `01XX` §7.1; riscos em `../06 - DICIONÁRIO DE SCRIPTS.md` (Derivas documentadas / riscos; shard R9 em `archive/`).

---

## 6. Anomalias de dados (não são bugs)

Valores que **podem ser confundidos com bugs** por quem herda o projeto, mas que são dados corretos.

### A-01 — Guamare/RN 2012 com PIB negativo

**Descrição**: 52 células (1 município × 1 ano × 52 semanas) com `pib_mil_reais = -19.046` e `pib_per_capita = -1.476`.

**Explicação**: É dado oficial do IBGE/SIDRA, refletindo ajuste contábil de royalties petrolíferos. Não é erro do pipeline.

**O que fazer**: Manter. Análises que usam `log(pib_per_capita)` tratarão como NaN (comportamento correto). Análises que usam PIB positivo devem filtrar (`pib_per_capita > 0`).

**Referência**: 02 §6.4; 04 §6.2.

---

### A-02 — Semanas 2023-W53 e 2025-W53

**Descrição**: A base inclui 2023-W53 e 2025-W53, que **não existem** no calendário CDC standard. Há 11.142 células com `eto_source='missing_*'` e `eto_sum=NULL`.

**Explicação**: A base original as incluiu por convenção (ou por erro de geração), mas o calendário CDC não tem 53 semanas nesses anos. As notificações estão em 2024-W01 e 2026-W01.

**O que fazer**: Filtrar por `is_transition_week = FALSE` em análises que não devem incluir transições. Ou filtrar por `eto_source NOT LIKE 'missing_%'`.

**Referência**: 02 §7.2; 04 §2.3.

---

### A-03 — Semanas 1999-W52 e 2026-W01

**Descrição**: 1999-W52 e 2026-W01 são semanas de transição CDC que caem nos extremos do período. Têm `populacao_total = NULL`, `incidencia_100k = NULL`, e clima limitado.

**Explicação**: O período nominal é 2000-W01 a 2025-W52; 1999-W52 e 2026-W01 são transições (a primeira pertence ao ano epidemiológico de 1999; a segunda, ao de 2026). O POPSVS não cobre 1999 nem 2026.

**O que fazer**: Filtrar por `is_transition_week = FALSE` em análises de incidência.

**Referência**: 02 §7.5; 04 §2.2.

---

### A-04 — 8 municípios sem BR-DWGD Zenodo

**Descrição**: 8 municípios (1504752, 4212650, 4220000, 4314548, 5006275, 5101837, 4202453, 2605459) não têm cobertura no BR-DWGD Zenodo. Ficam com `clima_source='nasa_power'` e `eto_source='hargreaves_calibrado'` (no período do gap).

**Explicação**: 6 foram criados após 2010 (não constam no BR-DWGD); 4202453 (Bombinhas/SC) e 2605459 (Fernando de Noronha/PE) estão fora da cobertura do Zenodo por razões específicas. Fernando de Noronha ainda teve `pr` imputado de município a 496 km (ver BUG-CLIMA-001).

**O que fazer**: Nada. É estrutural. Documentar como limitação (ver 02 §7.6).

**Referência**: 02 §3.5; 04 §9.2.

---

### A-05 — 32 municípios com `pr` imputado

**Descrição**: 32 municípios tiveram `pr` imputado por vizinho geográfico (haversine). Fernando de Noronha foi imputado de município a 496 km.

**Explicação**: Correção do BUG-CLIMA-001. Documentado em `mapa_imputacao_pr.csv`.

**O que fazer**: Nada. A flag `clima_source` não distingue "BR-DWGD original" de "BR-DWGD original com `pr` imputado"; para filtrar, usar o `mapa_imputacao_pr.csv`. Documentar como limitação (ver 02 §3.5).

**Referência**: 02 §3.5; 04 §11.1.

---

### A-06 — IDHM/Gini municipal só em anos de Censo; forward-fill pós-2010

**Descrição**: IDHM e Gini municipais existem para 1991, 2000 e 2010. A série PNAD 2012–2024 no Ipeadata não tem desagregação municipal. Para 2011–2025, `merge_final.py` faz forward-fill do valor de 2010.

**Explicação**: Limitação dos dados publicados, não bug de pipeline. A base trata IDHM/Gini como constantes após 2010, o que subestima mudança socioeconômica real.

**O que fazer**: Documentar como limitação em análises longitudinais. Não inventar desagregação municipal.

**Referência**: 02 limitações socioambientais; fichas `extrair_idhm_odata.py` / `extrair_gini_odata.py`; archive `01XX` §6.1.

---

## 7. Deriva documental (ponteiro)

Discordâncias **doc↔código** ou **doc↔doc** foram movidas para o registro central:

→ **[[../05 - DERIVA DOCUMENTAL]]**

IDs `D-01`…`D-09` adjudicated **closed** (07/12/2026) em `05` v1.3 — ver decisões/evidência lá (incl. fingerprint v3=80; path formalize). Este catálogo de bugs **não** duplica essas decisões.

---

## 8. Referências cruzadas

Documentos que contêm informação complementar sobre os bugs:

| Documento | O que contém |
|---|---|
| [[00 - ESTADO ATUAL DO DATASET]] | Estado da base, cobertura por variável, números-chave, backups |
| [[01 - MATERIAIS E MÉTODOS]] | Texto do artigo; seções 4.1-4.5 (harmonização), 5.1-5.4 (agregação), 6.1-6.5 (merge), 7 (Hargreaves) |
| [[02 - DECISÕES E LIMITAÇÕES]] | Seção 8 (lista canônica dos 20 bugs), seções 3-7 (decisões), seção 7 (limitações), seção 9 (decisões pendentes) |
| [[03 - REPRODUTIBILIDADE]] | Ordem de execução, tempos, troubleshooting, restore de backups |
| [[04 - DICIONÁRIO DE DADOS]] | Descrição das 80 colunas, cobertura, notas de imputação |
| [[06 - DICIONÁRIO DE SCRIPTS]] | Fichas dos 54 scripts; notas de uso; bugs históricos por script |
| [[05 - DERIVA DOCUMENTAL]] | Discordâncias doc↔código / doc↔doc (`D-*`, status open) |
| `archive/01XX - DETALHAMENTO DE BUGS.md` | Narrativa legado (arquivada); conteúdo único fundido aqui / em 05 |

---

## 9. Estatísticas do catálogo

| Métrica | Valor |
|---|---|
| Bugs corrigidos | 21 |
| Bugs críticos | 5 |
| Bugs importantes | 11 |
| Bugs menores | 5 |
| Riscos operacionais | 8 |
| Anomalias de dados | 6 |
| Deriva documental | ver [[../05 - DERIVA DOCUMENTAL]] (não contada aqui) |
| Casos perdidos pelo bug de maior impacto (BUG-SINAN-003) | 5.687.091 |
| Municípios afetados pelo bug de maior alcance (BUG-SINAN-001) | dezenas (não contabilizado) |
| Células com flag errada (BUG-F2-002 + BUG-F2-003) | 7.083 + 378 = 7.461 |
| Linhas de base com `clima_source` errado (BUG-F2-004) | 1.051.407 (todo o gap) |
| Células com PIB errado (BUG-F3-001) | 52 (2 anos × 26 semanas para 1 município) |

---

## 10. Notas de versão

| Versão | Data | Mudanças |
|---|---|---|
| 1.0 | 10/11/2026 | Documento inicial. 20 bugs (seção 8 do 02), 7 riscos, 5 anomalias, 3 divergências documentais (então no §7) |
| 1.1 | 07/12/2026 | Único catálogo LIVE. §7 → ponteiro para `05 - DERIVA DOCUMENTAL`. Fundido do `01XX`: BUG-AGREG-002, notas SINAN-003 / F2-002, R-08, A-06. `01XX` arquivado |

Este documento deve ser atualizado quando:

- Um novo bug for encontrado e corrigido (adicionar entrada, atribuir ID)
- Um bug corrigido for reintroduzido (atualizar status, adicionar nota)
- Um risco operacional se materializar (mover para bugs)
- Uma anomalia de dado for resolvida (remover, se for o caso)
- Uma deriva documental for identificada (adicionar em [[../05 - DERIVA DOCUMENTAL]], não aqui)

**IDs são estáveis**: uma vez atribuídos, não mudam. Se um bug for reaberto, mantém o ID e o status muda para `reaberto`.

**Para o herdeiro**: se você encontrar um problema de pipeline que não está aqui, adicione `BUG-*` / `R-*` / `A-*` e atualize a seção 9. Se for discordância entre docs ou doc↔código, abra `D-*` em 05.