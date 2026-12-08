
> **ARQUIVADO** (07/12/2026). Catálogo LIVE: `../02XX - BUGS CONHECIDOS.md`. Deriva documental (`D-*`): `../../05 - DERIVA DOCUMENTAL.md`. Conteúdo único foi fundido nesses destinos; este arquivo permanece só como histórico narrativo.

Organizo os bugs por área do pipeline. Para cada um: **descrição**, **causa raiz**, **impacto**, **como foi detectado**, **correção aplicada**, e **estado atual** (corrigido / mitigado / documentado como limitação).

Separo em três categorias de evidência:
- **[CÓDIGO]**: o bug está explicitamente documentado no código (cabeçalho, comentário, `Fix N`).
- **[INFERIDO]**: o bug é visível no código, mas não está documentado como bug (foi reconstruído por análise).
- **[HANDOFF]**: o bug é mencionado no handoff, mas não está detalhado no código (precisa conferir no `02_DECISOES_E_LIMITACOES.md` seção 8).

---

## 1. Pipeline SINAN

### 1.1 Classificação de casos por período (2000-2013 zerado)

**Evidência:** [INFERIDO] (o bug está visível no código; a correção está no `reconstruir_sinan_v3.py`)

**Descrição:** O `harmonizar_sinan.py` tem a função `classificar_final` que mapeia apenas os códigos `10`, `11`, `12`, `13` para "Confirmado" e `5` para "Descartado". Qualquer outro código vira "Ignorado".

```python
def classificar_final(serie):
    s = serie.astype(str).str.strip()
    resultado = pd.Series("Ignorado", index=s.index)
    resultado[s.isin(["10", "11", "12", "13"])] = "Confirmado"
    resultado[s == "5"] = "Descartado"
    return resultado
```

**Causa raiz:** O SINAN mudou o dicionário de dados em 2014. Antes de 2014, `classi_fin` usava códigos de 1 a 4 para "Confirmado"; a partir de 2014, passou a usar 10 a 13. O `harmonizar_sinan.py` foi escrito olhando só o dicionário novo.

**Impacto:** Todos os casos de 2000 a 2013 eram classificados como "Ignorado". Na agregação subsequente, `casos_confirmados` ficava zerado para esses anos. Como a base final tem ~21,5M de casos confirmados e boa parte é de 2000-2013, **~14 anos de dados eram perdidos silenciosamente** — o script não falhava, só produzia um agregado errado.

**Como foi detectado:** O `diagnosticar_classificacao.py` mostrou a distribuição de `con_classi` (2000-2006), `classi_fin` (2007-2013) e `classi_fin` (2014+). A saída revelou que os códigos 1-4 apareciam em todos os anos pré-2014 e não estavam mapeados. O total de casos confirmados por ano no agregado era zero para 2000-2013, o que é epidemiologicamente impossível.

**Correção:** O `reconstruir_sinan_v3.py` refaz a classificação via `classificar_por_periodo`:

```python
# 2000-2006: con_classi (1-4 = Confirmado, 5 = Descartado)
# 2007-2013: classi_fin (1-4 = Confirmado, 5 = Descartado)
# 2014+: classi_fin (10-13 = Confirmado, 5 = Descartado)
```

O `harmonizar_sinan.py` **não foi corrigido**; a coluna `classificacao_final` dele é **ignorada** pelo `reconstruir_sinan_v3.py`, que usa as colunas originais (`con_classi`, `classi_fin`) preservadas pelo harmonizador.

**Estado atual:** corrigido no `reconstruir_sinan_v3.py`. O `harmonizar_sinan.py` continua com a limitação, mas é inofensiva porque seu output é consumido por um script que não confia na coluna bugada.

---

### 1.2 Reconstrução interna do agregado SINAN no `merge_final.py`

**Evidência:** [INFERIDO] (o risco está visível no código; a correção é operacional)

**Descrição:** O `merge_final.py` tem uma função `agregar_sinan()` que, se o `sinan_semanal_agregado.parquet` **não existir**, reconstrói o agregado a partir do harmonizado usando `classificacao_final` (a coluna bugada do item 1.1).

```python
def agregar_sinan():
    if ARQ_SINAN_SEMANAL.exists():
        print(f"✓ {ARQ_SINAN_SEMANAL.name} já existe, reutilizando.")
        return pd.read_parquet(ARQ_SINAN_SEMANAL)
    # ... se não existe, reconstrói usando classificacao_final ...
```

**Causa raiz:** O `merge_final.py` foi escrito antes do `reconstruir_sinan_v3.py`, na época em que a reconstrução interna era a única forma de gerar o agregado. Depois que o `reconstruir_sinan_v3.py` foi criado, o `agregar_sinan()` virou um fallback perigoso: se o agregado for deletado, ele recria com a classificação errada.

**Impacto:** Se alguém deletar o `sinan_semanal_agregado.parquet` (ou rodar `merge_final.py` em uma máquina limpa) sem rodar `reconstruir_sinan_v3.py` antes, a base final terá ~14 anos de casos confirmados zerados, e o row count pode bater (7.604.415) mas o total de casos (21.587.091) não. O `verificar_pos_promocao.py` detectaria a divergência de casos, mas só **depois** de o arquivo errado ter sido promovido.

**Como foi detectado:** Análise cruzada do código de `merge_final.py` e `reconstruir_sinan_v3.py`. Não há registro de que tenha acontecido na prática.

**Correção:** Operacional. A ordem de execução no `03_REPRODUTIBILIDADE.md` deve deixar claro: **sempre rodar `reconstruir_sinan_v3.py` antes de `merge_final.py`**, e **nunca deletar o `sinan_semanal_agregado.parquet`**. Uma correção de código seria remover o fallback e abortar se o arquivo não existir.

**Estado atual:** mitigado por ordem de execução. O risco permanece para quem rodar os scripts fora de ordem.

---

### 1.3 `cod_mun` de 6 dígitos não casava com a base de 7

**Evidência:** [INFERIDO] (o bug está no harmonizado; a correção está no `reconstruir_sinan_v3.py`; diagnóstico no `diagnosticar_cod_mun.py`)

**Descrição:** O SINAN usa códigos de município de 6 dígitos em alguns anos (formato antigo do IBGE, sem o dígito verificador). A base analítica usa 7 dígitos. O `harmonizar_sinan.py` faz `str.zfill(7)`, o que transforma `355030` em `0355030` (errado; o correto é `3550308`).

**Causa raiz:** O `zfill(7)` só funciona se o código original já for de 7 dígitos (ou se o zero à esquerda for o dígito correto, o que não é o caso). Para códigos de 6 dígitos, o correto é mapear via lista oficial do IBGE, não preencher com zero.

**Impacto:** Municípios com código de 6 dígitos no SINAN ficavam com `cod_mun = 0XXXXXX`, que não casava com nenhum município da base (que usa `XXXXXXY`). Na agregação, esses casos eram descartados ou ficavam órfãos.

**Como foi detectado:** O `diagnosticar_cod_mun.py` comparou o conjunto de `cod_mun` do agregado com a lista oficial do IBGE e mostrou que havia códigos inválidos de 6 dígitos. O script também mostrou que a maioria dos códigos "inválidos" eram, na verdade, códigos de 6 dígitos que precisavam ser mapeados.

**Correção:** O `reconstruir_sinan_v3.py` implementa `corrigir_cod_mun` com três casos:
1. Já é 7 dígitos e válido → mantém
2. É 6 dígitos → mapeia via `mapa_6_para_7` (construído a partir da lista oficial do IBGE)
3. É 7 dígitos mas inválido → tenta remover zero à esquerda e mapear como 6 dígitos

O `mapa_6_para_7` é construído assim: para cada código oficial de 7 dígitos, guarda os 6 primeiros como chave. Isso funciona porque o dígito verificador é o último e o prefixo de 6 é único no IBGE.

**Estado atual:** corrigido no `reconstruir_sinan_v3.py`. O `harmonizar_sinan.py` continua com o `zfill` ingênuo, mas o `reconstruir_sinan_v3.py` refaz o mapeamento.

---

### 1.4 `sem_not` em formatos inconsistentes

**Evidência:** [INFERIDO] (idem 1.3)

**Descrição:** O campo `sem_not` (semana de notificação) aparece em formatos diferentes ao longo dos anos:
- `YYYYWW` (6 dígitos, ano primeiro): ex. `202410` = ano 2024, semana 10
- `WWYYYY` (6 dígitos, semana primeiro): ex. `492000` = semana 49, ano 2000
- `YYWW` (4 dígitos): ex. `0201` = ano 2002, semana 01

O `harmonizar_sinan.py` faz `sem.str[:4]` para ano e `sem.str[4:6]` para semana, assumindo **sempre** `YYYYWW`. Para os outros formatos, o resultado é lixo.

**Causa raiz:** O harmonizador foi escrito assumindo um formato único, mas o SINAN mudou o formato ao longo dos anos.

**Impacto:** Para os anos em `WWYYYY`, `ano_epi` recebia a semana como ano (ex. `4920`) e `sem_epi` recebia `00`. Para os anos em `YYWW`, `ano_epi` recebia `0201` (que é interpretado como ano 201) e `sem_epi` ficava `NaN`. Esses registros eram filtrados por `mask_ok`, e os casos eram perdidos.

**Como foi detectado:** O `diagnosticar_cod_mun.py` mostrou uma amostra de registros removidos com `ano_epi` inválido (ex. 49, 50) e `sem_not` de 4 dígitos. O `diagnosticar_e_corrigir_sinan.py` mostrou a distribuição de `ano_epi` inválidos por ano.

**Correção:** O `reconstruir_sinan_v3.py` implementa `corrigir_sem_not` que:
- Para 6 dígitos: tenta `YYYYWW` (ano em [2000, 2025], semana em [1, 53]); se falhar, tenta `WWYYYY` (semana em [1, 53], ano em [2000, 2025]). Prioriza `YYYYWW` quando ambos são válidos (raro).
- Para 4 dígitos: `YYWW` (ano = 2000 + YY).
- Outros: `NaN`.

**Estado atual:** corrigido no `reconstruir_sinan_v3.py`.

---

### 1.5 Classificação por período nas versões anteriores

**Evidência:** [INFERIDO] (comparação entre `reconstruir_sinan_correto.py`, `diagnosticar_e_corrigir_sinan.py` e `reconstruir_sinan_v3.py`)

**Descrição:** As versões `reconstruir_sinan_correto.py` e `diagnosticar_e_corrigir_sinan.py` corrigem `cod_mun` (item 1.3) e `sem_not` (item 1.4), mas **não** refazem a classificação por período (item 1.1). Elas usam `classificacao_final` do harmonizado, que só reconhece 10-13.

**Causa raiz:** Essas versões foram escritas antes de o bug de classificação ter sido descoberto. Elas atacam os sintomas visíveis (códigos inválidos, semanas inválidas) mas não a causa do total de casos errado.

**Impacto:** Rodar essas versões gera um agregado com `cod_mun` e `sem_epi` corretos, mas com `casos_confirmados` zerado para 2000-2013. É um estado intermediário pior que o original, porque dá a falsa impressão de que o problema está resolvido.

**Como foi detectado:** Comparação do total de casos confirmados por ano entre as três versões e os valores de referência (2013 ~590/100k etc.).

**Correção:** O `reconstruir_sinan_v3.py` adiciona `classificar_por_periodo` e é a versão final.

**Estado atual:** as duas versões anteriores estão descartadas.

---

## 2. Pipeline de clima

### 2.1 `pr` 100% NaN em alguns municípios

**Evidência:** [INFERIDO] (o problema está nos dados; as três versões de `corrigir_pr_faltante` documentam a evolução)

**Descrição:** Alguns municípios (não apenas os 6 desmembrados) tinham `pr` 100% NaN no BR-DWGD diário. O `brclimr` (usado no `extrair_clima_brdwgd.R`) não retornava `pr` para eles, por razões que não são claras (possivelmente falha na extração de zonal statistics para municípios com geometria complexa ou pequena).

**Causa raiz:** O `brclimr` faz uma chamada HTTP por município/indicador; para alguns municípios, a API retornava vazio ou erro, e o `tryCatch` do `extrair_clima_brdwgd.R` engolia o erro, deixando `pr` como NaN.

**Impacto:** Municípios com `pr` 100% NaN ficavam com `pr_sum` NaN em todas as semanas do período BR-DWGD (2000-2020), o que impedia a análise de correlação clima × casos para eles. Se muitos municípios fossem afetados, a análise regional ficaria enviesada.

**Como foi detectado:** O `diagnostico_clima.py` e o `sanity_clima.py` mostraram a distribuição de NaN por município e identificaram os municípios 100% NaN.

**Correção:** Três tentativas em ordem crescente de precisão:
- **v1 (`corrigir_pr_faltante.py`)**: tenta re-extrair do `brclimr` via wrapper Python (que não existe em Python, só em R) e, como fallback, imputa pelo código IBGE mais próximo. **Problemas:** (a) a importação `from brclimr import fetch_data` sempre falha; (b) código IBGE mais próximo não é proximidade geográfica; (c) remove linhas NaN antes de imputar, mudando o número de linhas por município.
- **v2 (`corrigir_pr_faltante_v2.py`)**: imputa pelo código IBGE mais próximo **na mesma UF**, sem remover linhas. **Problema:** ainda é proxy grosseiro.
- **v3 (`corrigir_pr_faltante_v3_geografico.py`)**: usa haversine com coordenadas reais, filtra por UF, restaura do backup antes de imputar, e salva `mapa_imputacao_pr.csv`. **É a versão correta.**

**Estado atual:** corrigido pela v3. O mapa de imputação está em `mapa_imputacao_pr.csv`, para documentação no artigo.

---

### 2.2 CDC sábado-based gera `sem_epi=0`

**Evidência:** [INFERIDO] (comparação entre `agregar_clima_semanal.py` v1 e `_v2.py`)

**Descrição:** A v1 do `agregar_clima_semanal` implementa o cálculo CDC com base no sábado que encerra a semana. A v2 usa a quinta-feira (regra CDC/MMWR correta).

**Causa raiz:** O CDC/MMWR define que a semana epidemiológica é a que contém pelo menos 4 dias do ano novo, e a quinta-feira é o dia de referência. A v1 usou sábado, o que gera `sem_epi=0` para datas de transição (e.g. 2000-01-01, que é sábado e pertence à semana 52 de 1999).

**Impacto:** Registros com `sem_epi=0` não casavam com nenhuma semana do SINAN (que usa 1-53), e eram filtrados. O período 2000-01-01 e 2000-01-02 (fim de 1999) ficava com `ano_epi=1999` e `sem_epi=52` na v2, mas `sem_epi=0` na v1.

**Como foi detectado:** O `validar_cdc` da v2 roda 9 datas de referência e asserta `(sem == 0).sum() == 0`. A v1 não tinha esse teste; a divergência foi notada ao comparar os agregados.

**Correção:** A v2 usa `thursday = dates + pd.to_timedelta(4 - dow_sun0, unit="D")` para calcular a quinta-feira de referência, e `first_thu` para o primeiro sábado do ano, com ajuste de uma semana quando 1º de janeiro é quinta/sexta/sábado.

**Estado atual:** corrigido na v2. A v1 está descartada.

---

### 2.3 `sum()` sem `min_count=1` transforma semanas sem dado em `pr_sum=0`

**Evidência:** [INFERIDO] (comparação entre v1 e v2)

**Descrição:** A v1 do `agregar_clima_semanal` usa `pr_sum=("pr", "sum")` no `groupby.agg`. O pandas, por padrão, retorna 0 para `sum()` de uma série toda NaN (não NaN).

**Causa raiz:** O comportamento padrão do pandas para `sum()` é tratar NaN como 0. Para variáveis extensivas (chuva, ETo), isso é errado: uma semana sem dado não é uma semana com 0 mm de chuva.

**Impacto:** Semanas em que o BR-DWGD (ou o NASA POWER) não tinha dado ficavam com `pr_sum=0` em vez de NaN. Na análise, essas semanas entravam como "seca" em vez de "dado ausente", enviesando a correlação chuva × casos e a imputação do Hargreaves.

**Como foi detectado:** O `sanity_clima.py` mostrou que algumas semanas tinham `pr_sum=0` com `n_dias_pr=0` (todos os dias NaN). A combinação é impossível: se não há dia com dado, a soma não pode ser 0.

**Correção:** A v2 usa `soma_com_nan(serie)` = `serie.sum(min_count=1)`. Se todos os valores são NaN, o resultado é NaN; senão, é a soma dos valores presentes.

**Estado atual:** corrigido na v2.

---

### 2.4 `eto_source='unknown'` na Fase 2 (v2.1)

**Evidência:** [CÓDIGO] (cabeçalho do `fase2_merge_brdwgd.py` v2.2)

**Descrição:** Na v2.1 do `fase2_merge_brdwgd.py`, a coluna `eto_source` recebia o valor `'unknown'` para células com `eto_sum IS NULL` que não eram explicitamente `missing_*`. Isso acontecia porque a lógica de CASE não cobria todos os casos.

**Causa raiz:** A v2.1 tentava distinguir apenas "tem ETo" (`brdwgd_zenodo`) de "não tem" (`nasa_power` ou `brdwgd_original`), mas não separava "não tem porque está fora da cobertura" (`missing_2024_2025`) de "não tem porque o produto não cobre" (`missing_brdwgd_gap`). Células que não se encaixavam em nenhum CASE ficavam com o default (ou NULL, que virava `'unknown'`).

**Impacto:** As 7.083 células com `'unknown'` eram, na verdade, os 6 municípios sem cobertura BR-DWGD (que deveriam ser `missing_brdwgd_gap`) mais algumas células de 2023-W53 (que também não têm ETo em nenhuma fonte). Sem a distinção, a Fase 2b (Hargreaves) não sabia quais células preencher.

**Como foi detectado:** O `investigar_unknown.py` cruzou `eto_source='unknown'` com `cod_mun` e `sem_epi` e revelou que eram os 6 municípios + 2023-W53.

**Correção:** A v2.2 do `fase2_merge_brdwgd.py` separa explicitamente:
- `missing_2024_2025` (Hargreaves vai preencher)
- `missing_brdwgd_gap` (gap real, não será preenchido)

E adiciona à `validate()`:
- `if src == "unknown": flag = " [ERRO: nao esperado]"` e conta `n_unknown`
- `if n_unknown > 0: print("[ERRO] ...")`

**Estado atual:** corrigido na v2.2.

---

### 2.5 `validate()` não checava `unknown` na Fase 2 (v2.1)

**Evidência:** [CÓDIGO] (cabeçalho do `fase2_merge_brdwgd.py` v2.2)

**Descrição:** A `validate()` da v2.1 imprimia a distribuição de `eto_source` mas não tratava `'unknown'` como erro. O script podia terminar com sucesso mesmo com 7.083 células `unknown`.

**Causa raiz:** A validação foi escrita antes de o `'unknown'` aparecer; quando o bug foi introduzido, a validação não foi atualizada.

**Impacto:** O script "passava" na validação e promovia a `_v2` com o bug. Só o `investigar_unknown.py` (rodado depois, manualmente) detectava o problema.

**Como foi detectado:** Revisão manual após a promoção; o `investigar_unknown.py` foi escrito justamente para isso.

**Correção:** A v2.2 adiciona as checagens (item 2.4).

**Estado atual:** corrigido na v2.2.

---

### 2.6 `baixar_nasa_power.py` sem tratamento de 429

**Evidência:** [INFERIDO] (o código do `baixar_nasa_power.py` não tem `if resp.status_code == 429`; o `retry_nasa_power.py` tem)

**Descrição:** O `baixar_nasa_power.py` faz `resp.raise_for_status()` sem tratar 429 (Too Many Requests). Com 10 workers e sem `time.sleep` entre requisições, a NASA POWER responde com 429 frequentemente.

**Causa raiz:** O script foi escrito assumindo que a API não tinha rate limit agressivo. A NASA POWER tem limite de ~10 req/min por IP, e o script dispara 10 requisições simultâneas.

**Impacto:** ~700-1.000 municípios falhavam na primeira passada. O script terminava com "sucesso" (porque tinha alguns dados), mas o Parquet final ficava incompleto.

**Como foi detectado:** O `unificar_clima.py` e o `sanity_clima.py` mostraram muitos municípios com `pr` 100% NaN após a unificação; a causa era que eles não tinham sido baixados do NASA POWER.

**Correção:** O `retry_nasa_power.py` foi escrito com:
- `WORKERS = 4` (reduzido de 10)
- `SLEEP_PER_WORKER = 8` (rate limiting explícito: 4 × 60/8 = 30 req/min, seguro)
- `RETRY = 5` (mais tentativas)
- `if resp.status_code == 429: time.sleep(90); continue` (espera 90s e tenta de novo)

**Estado atual:** mitigado pelo `retry_nasa_power.py`. O `baixar_nasa_power.py` continua sem tratamento de 429, mas é sempre seguido do retry.

---

### 2.7 `backfill_clima_faltantes.py` não é idempotente

**Evidência:** [INFERIDO] (o código não checa se as linhas já existem antes de adicionar)

**Descrição:** O `backfill_clima_faltantes.py` replica as linhas da mãe para os 6 municípios filhos, sem checar se o filho já tem linhas no arquivo. Se rodar duas vezes, duplica as linhas.

**Causa raiz:** O script foi escrito para rodar uma vez, sobre o arquivo original. Não há `if filho in clima["cod_mun"].unique(): skip`.

**Impacto:** Rodar duas vezes gera duplicatas (o filho aparece 2x por data), inflando o row count do BR-DWGD diário. O `unificar_clima.py` propaga as duplicatas, e o `agregar_clima_semanal_v2.py` faz `groupby` que pode somar duas vezes.

**Como foi detectado:** Não há registro de que tenha acontecido; o risco foi identificado na análise estática.

**Correção:** Operacional. O script cria backup `.parquet.bak` na primeira execução; se rodar de novo, é preciso restaurar o backup antes. Uma correção de código seria adicionar `if filho in clima["cod_mun"].unique(): skip`.

**Estado atual:** mitigado por backup. O risco permanece para quem rodar duas vezes sem restaurar.

---

### 2.8 `corrigir_pr_faltante_v3` depende do backup `.bak2`

**Evidência:** [CÓDIGO] (`if not BACKUP.exists(): print("✗ Backup não encontrado"); return`)

**Descrição:** A v3 do `corrigir_pr_faltante` restaura do backup `.parquet.bak2` antes de imputar. Se o backup não existir (porque a v1 ou v2 não rodou), o script aborta.

**Causa raiz:** A v3 foi escrita para ser aplicada sobre o estado **original** (não sobre uma versão já imputada). O backup `.bak2` é criado pela v1 (`corrigir_pr_faltante.py`).

**Impacto:** Se alguém rodar só a v3 em uma máquina limpa, sem o `.bak2`, o script aborta. O `.bak2` não é versionado; se for perdido, a v3 não roda.

**Como foi detectado:** Análise estática do código.

**Correção:** Operacional. Rodar `corrigir_pr_faltante.py` (v1) uma vez para criar o `.bak2`, ou copiar manualmente o `.parquet` para `.parquet.bak2`. Uma correção de código seria criar o backup automaticamente se não existir.

**Estado atual:** documentado. O backup `.bak2` deve ser mantido.

---

## 3. Fase 3 — Merge do PIB

### 3.1 `JOIN` com `d.ano_epi` em vez de `d.ano` (Fix 1)

**Evidência:** [CÓDIGO] (`fase3_merge_pib.py` v2, cabeçalho Fix 1)

**Descrição:** O `LEFT JOIN` do PIB 2022-2023 usava `b.ano_epi = d.ano_epi`. Mas o `pib_2022_2023.parquet` tem coluna `ano`, não `ano_epi`.

**Causa raiz:** O autor do script assumiu que o Parquet do PIB seguia o mesmo schema da base (com `ano_epi`). O `fase1_pib_2022_2023.py` salva com `ano` (não `ano_epi`), porque o PIB é anual e não tem semana.

**Impacto:** O `JOIN` falhava silenciosamente (ou com erro de "column not found", dependendo da versão do DuckDB). Se falhasse, `d.pib_mil_reais` era sempre NULL, e `COALESCE(d.pib_mil_reais, b.pib_mil_reais)` mantinha o PIB antigo (de SIDRA). Para 2022-2023, isso significava que `pib_mil_reais` era o valor de 2021 (último do SIDRA), e `pib_per_capita` era calculado com PIB de 2021 e população de 2022/2023, resultando em valores absurdos. **52 células ficaram com `pib_per_capita <= 0`** (sinal de divisão por valor negativo ou zero).

**Como foi detectado:** O `investigar_pib_zero.py` cruzou `pib_per_capita <= 0` com `pib_mil_reais` e `pib_source` e mostrou que as células afetadas tinham `pib_source='sidra_5938'` (PIB antigo) mesmo em 2022-2023 (que deveria ser `ibge_2022_2023`).

**Correção:** `b.ano_epi = d.ano` (Fix 1).

**Estado atual:** corrigido na v2.

---

### 3.2 `sanity_*` com `read_parquet('{table}')` em vez de `FROM {table}` (Fix 2)

**Evidência:** [CÓDIGO] (`fase3_merge_pib.py` v2, cabeçalho Fix 2)

**Descrição:** As funções `sanity_incidencia` e `sanity_regional` usavam `FROM read_parquet('{table}')` em vez de `FROM {table}`. O `{table}` é `"base_v3"`, que é uma **tabela temporária** criada pelo `merge_pib()`, não um arquivo.

**Causa raiz:** O autor copiou o padrão de outras queries (que leem Parquets) sem perceber que `base_v3` é uma tabela, não um arquivo.

**Impacto:** As queries de sanity liam o **Parquet antigo** (`base_analitica_dengue_2000_2025.parquet`, a v1) em vez da `base_v3` recém-criada. Os números de incidência e gradiente regional eram os da v1, mascarando o bug do Fix 1 (que só apareceria na v3). O script "passava" no sanity mesmo com a v3 errada.

**Como foi detectado:** Ao revisar os resultados do `sanity_incidencia`, os números eram idênticos aos da v1 (pré-Fase 3), o que é suspeito: a Fase 3 deveria mudar o PIB e, portanto, a incidência (que depende de PIB para o denominador? não, incidência depende de população; o sanity é de casos, não de PIB). O autor notou que os números não refletiam o estado da v3 e investigou.

**Correção:** `FROM {table}` em vez de `FROM read_parquet('{table}')` (Fix 2).

**Estado atual:** corrigido na v2.

---

### 3.3 `* EXCLUDE` ambíguo (Fix 3)

**Evidência:** [CÓDIGO] (`fase3_merge_pib.py` v2, cabeçalho Fix 3)

**Descrição:** A query usava `* EXCLUDE (pib_mil_reais, pib_per_capita)` no `SELECT` do `LEFT JOIN`. Como o `pib_2223` também tem `pib_mil_reais`, o DuckDB ficava ambíguo sobre qual `pib_mil_reais` excluir (o da base ou o do PIB).

**Causa raiz:** O `SELECT *` com `EXCLUDE` no contexto de um `JOIN` não especifica de qual tabela vem cada coluna. O DuckDB, ao invés de escolher a da esquerda, levanta erro de ambiguidade ou escolhe a errada.

**Impacto:** A query falhava com "ambiguous column" ou pior: excluía a coluna errada, deixando `pib_mil_reais` duplicado no resultado (uma vez da base, uma vez do PIB).

**Como foi detectado:** Erro de execução do DuckDB ao rodar o `merge_pib()`.

**Correção:** `b.* EXCLUDE (pib_mil_reais, pib_per_capita)` — o prefixo `b.` força o uso da coluna da base. (Fix 3)

**Estado atual:** corrigido na v2.

---

### 3.4 `casos_ano` sem filtro de população (Fix 4)

**Evidência:** [CÓDIGO] (`fase3_merge_pib.py` v2, cabeçalho Fix 4)

**Descrição:** No `sanity_incidencia`, a CTE `casos_ano` somava `casos_confirmados` de todos os municípios, **sem** filtrar `populacao_total > 0`. Mas a CTE `pop_ano` filtrava `populacao_total > 0`. O `JOIN` entre as duas usava `ano_epi`, mas os conjuntos de municípios eram diferentes.

**Causa raiz:** O filtro `populacao_total > 0` foi aplicado só na população, não nos casos. A justificativa original era que "casos não dependem de população"; mas, para a incidência (casos / população), o numerador e o denominador precisam ser calculados sobre o mesmo conjunto de municípios.

**Impacto:** A incidência nacional por ano incluía casos de municípios sem população (1999-W52, 2026-W01, ou muns sem pop no ano), inflando levemente a incidência. A diferença é pequena (poucos casos em 1999-W52 e 2026-W01), mas é um erro metodológico.

**Como foi detectado:** Comparação com os valores de referência (2013 ~590, 2015 ~650, etc.); a diferença era pequena mas sistemática.

**Correção:** Adicionar `populacao_total > 0` no `casos_ano`. (Fix 4)

**Estado atual:** corrigido na v2.

---

## 4. Fase 2b — Hargreaves

### 4.1 Observações não-críticas

**Evidência:** [HANDOFF] (o handoff menciona 4 observações; o código não as detalha)

**Descrição:** O handoff lista 4 observações não-críticas do `fase2b_hargreaves.py`:
- 2023-W53/2025-W53: a semana CDC 53 existe em alguns anos; a observação pode estar desatualizada (2025 não tem W53)
- 8 muns mudam de fonte: alguns municípios passam de `nasa_power` para `hargreaves_calibrado`
- 1999-W52 com flag errada: `is_transition_week` marca TRUE, mas o período de aplicação não cobre 1999
- Memória de `base_h`: a tabela intermediária fica na memória até o final do script

**Causa raiz:** São peculiaridades do script, não bugs que quebram o pipeline.

**Impacto:** Nenhum impacto funcional; são observações para documentação.

**Como foi detectado:** Revisão do autor durante a escrita do handoff.

**Correção:** Nenhuma necessária; documentadas no handoff.

**Estado atual:** documentadas. **Recomendo conferir o `02_DECISOES_E_LIMITACOES.md` seção 8** para a lista definitiva, porque o código não as detalha.

---

### 4.2 Sem prompt de confirmação (divergência handoff × código)

**Evidência:** [INFERIDO] (o código não tem `input()`, mas o handoff diz que tem)

**Descrição:** O handoff afirma que `fase2b_hargreaves.py` pergunta antes de sobrescrever `_v4.parquet`. O código **não tem** esse prompt.

**Causa raiz:** O handoff foi escrito com base em uma versão anterior (ou planejada) do script que tinha o prompt; a versão final não o incluiu.

**Impacto:** Rodar o script sobrescreve `_v4.parquet` sem confirmação, o que pode ser problemático se o usuário não fez backup.

**Como foi detectado:** Comparação entre o handoff e o código.

**Correção:** Se o prompt for desejável, adicionar `input("Sobrescrever? [s/N]:")` antes do `COPY`. Não é um bug; é uma divergência documental.

**Estado atual:** documentado nas Notas de versão.

---

## 5. Fase 2 — BR-DWGD (bugs adicionais do handoff)

### 5.1 Os "8 bugs" do handoff

**Evidência:** [HANDOFF] (o handoff menciona 8; o cabeçalho do código documenta 2)

**Descrição:** O handoff diz que `fase2_merge_brdwgd.py` teve 8 bugs corrigidos. O cabeçalho do código documenta explicitamente 2 (v2.2: `eto_source='unknown'` e `validate()` sem checagem). Os outros 6 não estão no código.

**Causa raiz:** O código foi reescrito várias vezes (v1 → v2.0 → v2.1 → v2.2); o cabeçalho só registra as correções da v2.2.

**Impacto:** Não é possível catalogar os 6 bugs adicionais sem o `02_DECISOES_E_LIMITACOES.md` seção 8.

**Como foi detectado:** Comparação entre handoff e código.

**Correção:** Nenhuma; é uma lacuna documental. **Recomendo conferir o `02_DECISOES_E_LIMITACOES.md` seção 8** para a lista completa.

**Estado atual:** 2 documentados no código; 6 pendentes de confirmação no documento 02.

---

## 6. Socioambiental

### 6.1 Série PNAD 2012-2024 sem desagregação municipal

**Evidência:** [CÓDIGO] (`verificar_fontes_v2.py` S2) e [INFERIDO] (`merge_final.py`)

**Descrição:** O Ipeadata publica uma série PNAD 2012-2024, mas em nível regional/UF, não municipal. O IDHM e o Gini municipais existem apenas para 1991, 2000 e 2010 (Censo).

**Causa raiz:** A PNAD não tem representatividade municipal; o IBGE só publica IDHM/Gini municipal em anos de Censo.

**Impacto:** Para 2011-2025, o `merge_final.py` faz forward-fill do valor de 2010. Isso significa que a base trata o IDHM/Gini como **constante** de 2010 a 2025, o que subestima a melhoria socioeconômica real (especialmente em municípios que cresceram muito).

**Como foi detectado:** O `verificar_fontes_v2.py` testou a API OData com `NIVELID=4` e não encontrou dados municipais; a página da série com `TNIVID=4` não lista municípios.

**Correção:** Nenhuma; é uma limitação dos dados. Documentar no `02_DECISOES_E_LIMITACOES.md`.

**Estado atual:** documentado como limitação. O forward-fill é a melhor opção disponível.

---

### 6.2 `verificar_pos_promocao.py` espera 79 colunas

**Evidência:** [CÓDIGO] (`expected = 79`, comentário "75 originais + 4 flags")

**Descrição:** O script foi escrito antes da Fase 3 (que adiciona `pib_source`, totalizando 80 colunas). Se rodado hoje, imprime AVISO de schema.

**Causa raiz:** Ordem de escrita: `verificar_pos_promocao.py` é pré-Fase 3; a Fase 3 veio depois e adicionou uma coluna.

**Impacto:** Cosmético. O script não bloqueia; só imprime AVISO.

**Como foi detectado:** Análise estática do código.

**Correção:** Se quiser atualizar, mudar `expected = 80` e adicionar `pib_source` à lista de flags esperadas.

**Estado atual:** documentado. O script funciona (com AVISO).

---

## 7. População

### 7.1 `groupby.sum()` transforma NaN em 0

**Evidência:** [INFERIDO] (`processar_populacao.py`)

**Descrição:** O `processar_populacao.py` faz `base.groupby(["cod_mun", "ano"])["pop"].sum()`. Se um município tem todos os valores NaN em um ano, o `sum()` retorna 0, não NaN.

**Causa raiz:** Comportamento padrão do pandas: `sum()` de série toda NaN retorna 0.

**Impacto:** Municípios sem população em um ano ficam com `populacao_total = 0`, não NaN. O `merge_final.py` trata `populacao_total > 0` como condição para calcular `incidencia_100k`, então o impacto é mitigado (incidência fica NaN, não divisão por zero). Mas a semântica é "população ausente = 0", que é diferente de "população desconhecida = NaN".

**Como foi detectado:** Análise estática do código.

**Correção:** Se quiser distinguir, usar `min_count=1` no `sum()`. Não foi feito porque o `merge_final.py` já trata.

**Estado atual:** mitigado. Documentar no `02_DECISOES_E_LIMITACOES.md` se relevante.

---

## Resumo por severidade

| Severidade | Bugs | Impacto |
|---|---|---|
| **Crítico** | 1.1, 1.3, 1.4, 3.1 | Zeravam ou corrompiam grandes volumes de dados (2000-2013 sem casos; códigos/semanas inválidos; PIB errado) |
| **Importante** | 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 3.2, 3.3, 3.4 | Enviesavam análises (chuva=0 falso; ETo sem classificação; sanity mascarado) |
| **Menor** | 1.2, 1.5, 2.7, 2.8, 4.1, 4.2, 5.1, 6.1, 6.2, 7.1 | Riscos operacionais, limitações de dados, divergências documentais |

## Observação final

**11 bugs/riscos documentados** estão detalhados acima. Desses:
- **7 estão corrigidos no código** (1.1, 1.3, 1.4, 2.4, 2.5, 3.1, 3.2, 3.3, 3.4 — na verdade 9)
- **3 são mitigados operacionalmente** (1.2, 2.6, 2.7, 2.8)
- **6 são limitações documentadas** (4.1, 4.2, 5.1, 6.1, 6.2, 7.1)

**Recomendação:** para os itens marcados como [HANDOFF] (5.1, 4.1), conferir o `02_DECISOES_E_LIMITACOES.md` seção 8 antes de publicar o documento 06. O código é a fonte de verdade para os demais.