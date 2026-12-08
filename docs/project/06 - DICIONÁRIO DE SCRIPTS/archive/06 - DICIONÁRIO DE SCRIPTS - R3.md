
### Fase 2 — `baixar_brdwgd_zenodo.py` (v2)

**Propósito**: Baixar os seis Parquets de zonal statistics do BR-DWGD publicados no Zenodo (registro 13906834, cobertura 1961-01-01 a 2024-03-20), com verificação de MD5, retomada por `Range` e checagem de espaço em disco. Fornece os arquivos que `fase2_merge_brdwgd.py` consome.

**Entradas**:
- API do Zenodo: `https://zenodo.org/api/records/13906834`
- URLs de download: `https://zenodo.org/records/13906834/files/<nome>?download=1`
- Argumentos: `--list` (lista arquivos esperados), `--check` (consulta API, HEAD de cada arquivo, sem baixar), `--verify-only` (verifica MD5 dos já baixados), `--all` (baixa os 6 indicadores padrão), `--indicators "Tmax,Tmin,pr,RH,Rs,ETo"` (lista explícita).

**Saídas**:
- `DATASET CLIMA/brdwgd_zenodo/Tmax_3.2.3.parquet` (~1.5 GB)
- `Tmin_3.2.3.parquet` (~1.5 GB)
- `pr_3.2.3.parquet` (~1.4 GB)
- `RH_3.2.3.parquet` (~1.4 GB)
- `Rs_3.2.3.parquet` (~1.4 GB)
- `ETo_3.2.3.parquet` (~1.4 GB)
- `u2_3.2.3.parquet` (~1.4 GB, opcional; não é baixado por padrão)
- Total ~9 GB para os 6 indicadores.

**Dependências**:
- Python: requests, hashlib, shutil, argparse
- Nenhum outro script (é o primeiro passo da Fase 2).

**Tempo estimado**: 30-90 minutos (depende da velocidade da conexão; ~9 GB a 5-20 MB/s).

**Decisões embutidas**:
- **Fonte**: Zenodo v2 (registro 13906834), não o `brclimr` via R. A escolha do Zenodo foi feita porque o `brclimr` faz uma chamada HTTP por município, o que inviabiliza baixar 5.571 municípios; o Zenodo publica Parquets agregados prontos.
- **`INDICADORES_PADRAO = ["Tmax", "Tmin", "pr", "RH", "Rs", "ETo"]`**: seis indicadores, sem `u2` (vento). O vento não é usado no pipeline de dengue; `u2` fica disponível via `--indicators u2` mas não é baixado por padrão.
- **`UA = "Mozilla/5.0 (compatible; DenguePipeline/2.0)"`**: User-Agent explícito para evitar bloqueio do Zenodo.
- **`TIMEOUT = 60`** por requisição (não por chunk); **`CHUNK = 1 MB`** para streaming.
- **Retomada por `Range`**: se o arquivo local tem tamanho menor que o esperado, usa `Range: bytes=<existente>-` para retomar. Se o tamanho local é maior que o esperado, trata como corrompido e deleta antes de rebaixar.
- **Verificação MD5** ao final; se falha, considera o download corrompido e retorna `False` (não deleta automaticamente, para permitir inspeção manual).
- **Checagem de espaço em disco** antes de iniciar: `shutil.disk_usage(OUT_DIR).free > total_bytes * 1.1`.
- **Sem cache**: se o arquivo já está completo e com MD5 válido, o script usa `[SKIP]` e não rebaixa.

**Validações internas**:
- `--check`: HEAD na API do Zenodo, confirma tamanho e MD5 de cada arquivo antes de baixar
- `--verify-only`: MD5 dos arquivos já baixados
- `baixar_arquivo`: tamanho local (menor = retoma; maior = corrompido; igual = verifica MD5), tamanho final, MD5 final
- Verificação de espaço em disco
- `--indicators` valida que todos os nomes estão em `ARQUIVOS` (senão `exit 1`)

**Bugs históricos**: nenhum documentado. **O cabeçalho diz "v2 - revisado"**, sugerindo que a v1 tinha alguma limitação. Pelo código, a v2 tem retomada, verificação MD5, checagem de espaço e modo `--check` — provavelmente adicionados após a v1 ter baixado arquivos truncados sem avisar.

**Notas de uso**:
- Rodar `--check` primeiro, para confirmar que o Zenodo está acessível e que os tamanhos são os esperados.
- Rodar `--all` (ou `--indicators`) para baixar. Se a conexão cair no meio, rodar de novo: a retomada por `Range` continua de onde parou.
- Rodar `--verify-only` depois, para confirmar que todos os arquivos baixados têm MD5 válido.
- O script **não pergunta antes de baixar nem antes de sobrescrever**; arquivos completos com MD5 válido são pulados, mas arquivos truncados são deletados e rebaixados automaticamente.
- O `--indicators u2` baixa o vento, mas ele não é usado por `fase2_merge_brdwgd.py`. Se quiser, ignore.
- O `brclimr` (via `extrair_clima_brdwgd.R`) cobre apenas 2000-01-01 a 2020-07-31; o Zenodo cobre 1961-2024 e é o que fecha o gap de 2020-08 a 2024-03. As duas fontes são complementares, não substitutas.

---

### Fase 2 — `fase2_merge_brdwgd.py` (v2.2)

**Propósito**: Fazer o merge do BR-DWGD Zenodo (2020-W32 a 2024-W11) na base analítica, agregando os dados diários em semanas CDC, aplicando COALESCE com a base existente (NASA POWER para 2020-W32+), recalculando os lags de clima, adicionando as colunas `clima_source`, `eto_source`, `is_transition_week` e `sinan_status`, e validando que o row count e os casos se mantêm. Gera `_v2.parquet`.

**Entradas**:
- `DATASET CLIMA/brdwgd_zenodo/Tmax_3.2.3.parquet` (e os outros 5)
- `base_analitica_dengue_2000_2025.parquet` (base ativa, 75 colunas antes das flags)
- Argumentos: `--dry-run` (não grava `_v2.parquet`, mas executa tudo e imprime validações), `--skip-intermediate` (não salva `brdwgd_semanal_2020_2024.parquet`).

**Saídas**:
- `base_analitica_dengue_2000_2025_v2.parquet` (79 colunas: 75 originais + 4 flags)
- `brdwgd_semanal_2020_2024.parquet` (intermediário, opcional; colunas `cod_mun`, `ano_epi`, `sem_epi`, `tmax_mean`, `tmin_mean`, `tmed_mean`, `pr_sum`, `rh_mean`, `rs_mean`, `eto_sum`, `n_dias`, `n_dias_tmax`, `n_dias_pr`)
- Logs de validação detalhados.

**Dependências**:
- Python: duckdb, pandas
- Requer que `baixar_brdwgd_zenodo.py` tenha rodado (os 6 Parquets precisam existir).
- Requer que a base principal exista (a versão pré-Fase 2, com 75 colunas).

**Tempo estimado**: 5-10 minutos (a agregação do BR-DWGD diário em semanal e o merge são as etapas pesadas; o `COPY` final do parquet é rápido).

**Decisões embutidas**:
- **`DATE_START = 2020-08-02`** (início da 2020-W32) e **`DATE_END = 2024-03-16`** (fim da 2024-W11): delimita a janela de sobreposição entre BR-DWGD e NASA POWER. Antes de 2020-W32, a base já tem BR-DWGD original (via `extrair_clima_brdwgd.R`); depois de 2024-W11, o BR-DWGD Zenodo não cobre.
- **`EXCLUDE_MUNS = (4300001, 4300002)`**: dois municípios extintos que aparecem nos Parquets do BR-DWGD mas não na base. O filtro evita que o `LEFT JOIN` traga linhas órfãs.
- **`VARS`**: dicionário com `(fname, name_filter, agg)` por variável. **AVG para Tmax/Tmin/RH/Rs** (variáveis intensivas, média semanal), **SUM para pr/ETo** (variáveis extensivas, soma semanal). Essa é a decisão metodológica central da Fase 2: confundir AVG com SUM (ou usar `*_sum` do Parquet do Zenodo em vez de `*_mean`) daria valores errados.
- **`name_filter`**: cada Parquet do Zenodo tem múltiplos `name` (`*_mean`, `*_max`, `*_min`, `*_sum`, `*_count`). O script usa o `_mean` de cada um, **exceto** para pr/ETo, onde usa o `_mean` e depois soma as médias diárias na semana (é assim que o Zenodo publica: média espacial dos pixels, que é o que queremos somar no tempo). Essa escolha foi validada por `verificar_names_e_muns.py`.
- **`tmed_mean = (tmax_mean + tmin_mean) / 2`**: a base não tem `tmed_mean` original (o BR-DWGD original só publicava Tmax e Tmin); a Fase 2 **sintetiza** Tmed como média de Tmax e Tmin, e o pipeline inteiro passa a usá-la.
- **Recálculo de lags**: os lags de `tmax_mean`, `tmin_mean`, `tmed_mean`, `pr_sum`, `rh_mean` e `eto_sum` (1 a 4) são recalculados via `LAG(...) OVER (PARTITION BY cod_mun ORDER BY ano_epi, sem_epi)`. Isso é necessário porque o merge alterou os valores dessas variáveis para 2020-W32+; os lags antigos ficariam inconsistentes.
- **`clima_source`**:
  - `'brdwgd_zenodo'` se `d.pr_sum IS NOT NULL` (célula coberta pelo Zenodo)
  - `'brdwgd_original'` se `b.ano_epi < 2020 OR (b.ano_epi = 2020 AND b.sem_epi < 32)` (fora do gap, coberto pelo BR-DWGD original)
  - `'nasa_power'` caso contrário (gap do Zenodo, coberto pelo NASA POWER original)
- **`eto_source`** (v2.2 corrigiu isso):
  - `'brdwgd_zenodo'` se `d.eto_sum IS NOT NULL`
  - `'brdwgd_original'` se `b.ano_epi < 2020 OR (b.ano_epi = 2020 AND b.sem_epi < 32)`
  - `'missing_2024_2025'` se `b.ano_epi > 2024 OR (b.ano_epi = 2024 AND b.sem_epi > 11)` — essas são as células que a Fase 2b (Hargreaves) vai preencher
  - `'missing_brdwgd_gap'` caso contrário — os 6 municípios sem cobertura Zenodo e as semanas com `n_dias_pr < 7` no Zenodo (gap real, não será preenchido por Hargreaves)
- **`is_transition_week`**: `TRUE` para 1999-W52 e 2026-W01 (semanas de transição do calendário CDC que caem nos extremos do período).
- **`sinan_status`**: `'provisional'` para 2025, `'consolidated'` para 2000-2024, `NULL` para 1999 e 2026.

**Validações internas**:
- `build_date_lookup`: confirma que cada semana CDC tem exatamente 7 dias (senão avisa)
- `aggregate_brdwgd`: confirma ausência de duplicatas em `(cod_mun, ano_epi, sem_epi)` (aborta se houver); confirma 5.565 municípios (avisa se diferente)
- `merge_with_base`: confirma row count = 7.604.415 (avisa se diferente)
- `validate`:
  - Row count v2 vs v1 (deve ser igual)
  - Casos v2 vs v1 (deve ser igual)
  - Distribuição de `clima_source` (3 valores esperados)
  - Distribuição de `eto_source` (5 valores: brdwgd_zenodo, brdwgd_original, missing_2024_2025, missing_brdwgd_gap, e possivelmente unknown se houver bug)
  - **Consistência `eto_source` vs `eto_sum`**: `unknown` deve ser 0 (é erro); `missing_*` deve ser 100% NULL; `brdwgd_zenodo` deve ser 0% NULL; `brdwgd_original` pode ter ~0.8% NULL (gap ETo pré-2020-08)
  - Spot check de `pr_sum` 2022 para SP, Manaus, POA (v2 vs v1)
  - Verificação de lag: `pr_sum_lag1` de 2022-W01 (SP) deve ser igual a `pr_sum` de 2021-W52
  - 6 muns sem BR-DWGD (1504752, 4212650, 4220000, 4314548, 5006275, 5101837) devem ter `clima_source='nasa_power'`
  - 2023-W53 deve ter `eto_source='missing_brdwgd_gap'` (nenhuma fonte cobre ETo nessa semana)

**Bugs históricos**: o cabeçalho documenta **2 correções** em v2.2:
- **Bug v2.1**: `eto_source` era `'unknown'` para células com `eto_sum IS NULL` que não eram `missing_*`. Correção v2.2: separa `missing_2024_2025` (Hargreaves) de `missing_brdwgd_gap` (gap real).
- **Bug v2.1**: `validate()` não checava `'unknown'` como erro e não validava o prefixo `'missing_*'`. Correção v2.2: adiciona as checagens.

O handoff menciona **8 bugs corrigidos** ao longo da evolução. Os outros 6 (não explicitados no código, provavelmente das versões v1, v2.0, v2.1) devem estar no `02_DECISOES_E_LIMITACOES.md` seção 8. Pelo código e pelos comentários, os candidatos são:
- **Shadowing de `sep`**: o script usa uma função `sep(t)` para imprimir títulos, mas `sep` é uma palavra reservada/ambígua em alguns contextos. A v1 provavelmente colidia com algum import (e.g. `from os import sep`) e foi corrigida ao renomear.
- **`eto_source='nasa_power'` onde `eto_sum IS NULL`** (raiz do bug v2.1, ver acima)
- **`clima_source` baseado no join**: a v1 provavelmente derivava `clima_source` de `d.pr_sum IS NOT NULL` sem distinguir `brdwgd_original` de `nasa_power`; a v2 corrigiu.
- **`tmed_mean` não recalculado**: a v1 provavelmente deixava `tmed_mean` da base (NASA) e aplicava só Tmax/Tmin do BR-DWGD, gerando inconsistência.
- **Lags não recalculados**: a v1 provavelmente mantinha os lags antigos (NASA) para 2020-W32+, gerando inconsistência com as colunas base.
- **`n_dias` não preenchido**: a v1 provavelmente deixava `n_dias` do NASA (que não tinha a coluna), resultando em NULL.

**Nota:** a lista acima é inferida do código e dos comentários; a lista definitiva está no `02_DECISOES_E_LIMITACOES.md`. Não reproduza como fato sem conferir.

**Notas de uso**:
- Rodar **depois** de `baixar_brdwgd_zenodo.py` (os 6 Parquets precisam existir).
- Rodar **antes** de `fase3_merge_pib.py` e `fase2b_hargreaves.py`.
- **Pergunta antes de sobrescrever** `_v2.parquet` (prompt `[s/N]`). Em `--dry-run`, não pergunta.
- O script usa `SET memory_limit='8GB'`; em máquinas com menos RAM, a query pode falhar por OOM. Ajustar a variável no código se necessário.
- A seção `validate` é a mais importante; se `unknown > 0`, abortar e investigar. Se `missing_brdwgd_gap > 0`, isso é esperado (6 muns + 2023-W53) e será coberto por Hargreaves **exceto** os 6 muns, que ficarão permanentemente com NASA.
- O intermediário `brdwgd_semanal_2020_2024.parquet` é útil para depuração (ver `investigar_unknown.py`), mas pode ser pulado com `--skip-intermediate` para economizar tempo.
- Após a Fase 2, a base tem 79 colunas. A Fase 3 adiciona `pib_source` (→ 80) e a Fase 2b preenche `eto_sum` onde `eto_source='missing_2024_2025'`.

---

## Fase 2b — Hargreaves calibrado

### Fase 2b — `fase2b_hargreaves.py` (v2)

**Propósito**: Preencher `eto_sum` das células com `eto_source='missing_2024_2025'` (2024-W12 a 2026-W01, ~529.245 células) usando a equação de Hargreaves calibrada por regressão linear contra o BR-DWGD no período de sobreposição (2020-W32 a 2024-W11). Valida a calibração (R², MAPE, bias, estabilidade temporal e resíduo por região) e aborta se o coeficiente `b` estiver fora de [0.5, 1.5] ou se o R² out-of-sample for < 0.60 (a menos que `--force`). Gera `_v4.parquet`.

**Entradas**:
- `base_analitica_dengue_2000_2025.parquet` (a base ativa, com `eto_source='missing_2024_2025'` — presumivelmente a `_v3` já promovida)
- `DATASET CLIMA/parquets/municipios_coords.csv` (lat/lon dos 5.571 municípios; gerado por `baixar_nasa_power.py`)
- Argumentos: `--dry-run` (não grava `_v4.parquet`, mas executa tudo e imprime validações), `--force` (aplica mesmo com R² out-of-sample < 0.60).

**Saídas**:
- `base_analitica_dengue_2000_2025_v4.parquet` (80 colunas, ~1.394 MB)
- Logs detalhados: R² raw, R² calibrado, R² out-of-sample, MAPE, bias, resíduo por região, distribuição de `eto_source` (5 valores), consistência `eto_sum` vs `eto_source`.

**Dependências**:
- Python: duckdb, numpy, pandas
- Requer que `fase2_merge_brdwgd.py` tenha rodado (para `eto_source='missing_2024_2025'` existir) e que `fase3_merge_pib.py` tenha rodado (para a base ter 80 colunas com `pib_source`).
- Requer `municipios_coords.csv` (gerado por `baixar_nasa_power.py`).

**Tempo estimado**: 2-3 minutos (o gargalo é a construção da matriz de `Ra` — 5.571 muns × ~2.010 dias = ~11M células — e a regressão; o resto é rápido).

**Decisões embutidas**:
- **Período de validação (`VAL_DATE_START`/`VAL_DATE_END`)**: 2020-08-02 a 2024-03-16. Corresponde exatamente à janela de sobreposição BR-DWGD Zenodo — onde `eto_sum` real existe para calibrar.
- **Período de aplicação (`APP_DATE_START`/`APP_DATE_END`)**: 2024-03-17 a 2026-01-03. Corresponde às células `missing_2024_2025`.
- **Fórmula de Hargreaves**: `ETo = 0.0023 * (Tmed + 17.8) * sqrt(Tmax - Tmin) * (Ra / 2.45)`. Coeficientes padrão FAO-56. `Ra` é calculado por latitude e dia do ano, agregado por semana CDC (soma dos 7 dias).
- **Cálculo de `Ra`**: `Gsc = 0.0820 MJ/m²/min`, `dr` (inverso da distância Terra-Sol), `decl` (declinação solar), `ws` (ângulo horário do pôr do sol), `Ra` (radiação extraterrestre em MJ/m²/dia). Implementação idêntica à FAO-56.
- **Agregação semanal de `Ra`**: matriz `Ra[mun × day]` (5.571 × 2.010) multiplicada por uma matriz de indicadores `W[day × week]` (2.010 × ~287), resultando em `Ra_weekly[mun × week]`. Essa é a parte mais pesada.
- **Calibração afim**: `ETo_corr = a + b * ETo_harg_raw`, ajustada por `np.polyfit(y_pred, y_true, deg=1)` sobre o período de validação. Isso corrige viés sistemático e escala da fórmula de Hargreaves (que tende a superestimar em climas úmidos).
- **Aborto por `b`**: `if not (0.5 < b < 1.5)` → `sys.exit(1)`. Um `b` fora dessa faixa sugere bug de unidade (e.g. `Ra` em MJ/m²/dia em vez de mm/dia equivalente, ou `Tmed` em °F).
- **Estabilidade temporal**: treina 2020-2022, testa 2023-2024, calcula R² out-of-sample. Se < 0.60, aborta (a menos que `--force`). Isso protege contra calibração instável (e.g. se 2023-2024 teve El Niño e a relação mudou).
- **Resíduo por região**: R², MAPE e bias pós-calibração para CO, SE, S, N, NE. Não aborta, mas imprime; é diagnóstico.
- **Aplicação**: `COALESCE(b.eto_sum, a + b * h.eto_hargreaves)`. Só substitui onde `b.eto_sum IS NULL`; onde o BR-DWGD já preencheu, mantém.
- **`eto_source`**: `'hargreaves_calibrado'` se `h.eto_hargreaves IS NOT NULL AND b.eto_sum IS NULL AND b.eto_source LIKE 'missing_%'`; caso contrário, mantém o `b.eto_source` original.
- **Recálculo de lags**: `eto_sum_lag1..4` recalculados via `LAG(...) OVER (PARTITION BY cod_mun ORDER BY ano_epi, sem_epi)`. Os outros lags (Tmax, Tmin, Tmed, pr, rh) **não** são recalculados (não mudaram).
- **`* EXCLUDE` sem prefixo**: no recálculo de lags, usa `* EXCLUDE (...)` (não `b.* EXCLUDE`) porque está operando em `base_v4` (tabela própria, sem ambiguidade de join). Consistente com o uso em `fase3_merge_pib.py`, onde o prefixo `b.` é necessário por causa do `LEFT JOIN`.
- **Sem prompt de confirmação**: o script **não pergunta** antes de sobrescrever `_v4.parquet`. (O handoff afirma que pergunta; divergência documental, ver Notas.)

**Validações internas**:
- Existência de `COORDS_CSV` e `BASE_PARQUET` (aborta se faltar)
- `coords["cod_mun"]` com 7 dígitos, latitude entre -33 e +5 (Brasil)
- `build_date_lookup`: `n_weeks` esperado (~287 para 2020-08-02 a 2026-01-03)
- `base_h`: confirma que `ra_mj_sum IS NULL` apenas para semanas CDC inexistentes (não deve haver surpresa)
- `eval_metrics` raw: R², corr, MAPE, bias. **R² raw > 0.40 não é abortado no código** (o handoff diz que aborta; o código só imprime). A calibração afim pode recuperar R² baixo.
- `b` em [0.5, 1.5] — **aborta** se fora
- `m_oos["r2"] > 0.60` — **aborta** se fora e `--force` não passado
- `residuo por região` — imprime, não aborta
- `base_v4`: row count = 7.604.415 (verifica)
- `null_eto` pós-aplicação (deve ser 0 nas células que eram `missing_2024_2025`)
- Distribuição de `eto_source` pós-aplicação (5 valores)
- Consistência `eto_sum` vs `eto_source` (missing_* deve ser 0% NULL pós-aplicação, exceto se Hargreaves falhou para algum mun)
- Row count = 7.604.415 (hardcoded)
- Casos = 21.587.091 (hardcoded)
- `COPY` final com duração e tamanho

**Bugs históricos**: nenhum bloqueante. **4 observações não-críticas** (do handoff):
- **2023-W53/2025-W53**: a semana CDC 53 existe em alguns anos (2020, 2026). O script cobre 2025-W53? `APP_DATE_END = 2026-01-03` cobre 2026-W01, não 2025-W53. **Na prática, 2025 não tem W53** (o calendário CDC não tem semana 53 em 2025). A observação do handoff pode estar desatualizada ou se referir a 2020-W53 (que é coberto pelo BR-DWGD, não pelo Hargreaves).
- **8 muns mudam de fonte**: alguns municípios passam de `nasa_power` (na Fase 2) para `hargreaves_calibrado` (na Fase 2b) se estavam com `missing_2024_2025`. O script não filtra; só aplica. Isso é esperado.
- **1999-W52 com flag errada**: 1999-W52 está fora do período de aplicação, mas o `is_transition_week` da Fase 2 marca como TRUE. Não afeta Hargreaves.
- **Memória de `base_h`**: `base_h` é uma tabela DuckDB intermediária que fica na memória até o `DROP` (que não acontece no script; o `con` é fechado no final, liberando). Em máquinas com 8 GB, pode ser apertado.

**Nota:** as 4 observações acima vêm do handoff; o código não as explicita. A observação de "2023-W53/2025-W53" merece verificação manual (2025 não tem W53 no calendário CDC).

**Notas de uso**:
- Rodar **depois** de `fase2_merge_brdwgd.py` (para `missing_2024_2025` existir) e **depois** de `fase3_merge_pib.py` (para a base ter 80 colunas). A ordem no `03_REPRODUTIBILIDADE.md` é Fase 2 → Fase 3 → Fase 2b.
- Rodar `--dry-run` primeiro, para ver R² raw, R² calibrado, MAPE e bias antes de aplicar.
- Se `R² out-of-sample < 0.60` e o usuário tem razão para acreditar que a calibração é válida, usar `--force`. Isso é documentado no relatório final do script.
- O script **não pergunta** antes de sobrescrever `_v4.parquet` (divergência com o handoff). Se o arquivo já existe, sobrescreve direto.
- O script imprime um bloco "Documentar em Materiais e Metodos" no final, com o texto sugerido para o artigo (coeficientes `a`, `b`, R²). Esse texto deve ser conferido contra o `01_MATERIAIS_E_METODOS.md`.
- O script usa `SET memory_limit='8GB'`; em máquinas com menos RAM, ajustar.
- A matriz `Ra` é computada em numpy (não em DuckDB); é o passo mais lento (~1-2 min). O resto é DuckDB.

---

## Fase 3 — Merge do PIB

### Fase 3 — `fase3_merge_pib.py` (v2)

**Propósito**: Fazer o merge do PIB municipal 2022-2023 (do `pib_2022_2023.parquet` gerado pela Fase 1) na base analítica, recalculando `pib_per_capita` e adicionando `pib_source` (para rastrear se o PIB veio do SIDRA 2002-2021 ou do IBGE 2022-2023). Gera `_v3.parquet`.

**Entradas**:
- `DATASET SOCIOAMBIENTAL/pib_2022_2023.parquet` (gerado pela Fase 1)
- `base_analitica_dengue_2000_2025.parquet` (base ativa, presumivelmente a `_v2` já promovida, com 79 colunas)
- Argumentos: `--dry-run` (não grava `_v3.parquet`, mas executa tudo e imprime validações).

**Saídas**:
- `base_analitica_dengue_2000_2025_v3.parquet` (80 colunas: 79 + `pib_source`)
- Logs de merge e validação.

**Dependências**:
- Python: duckdb
- Requer que `fase1_pib_2022_2023.py` tenha rodado.
- Requer que `fase2_merge_brdwgd.py` tenha rodado (ou que a base ativa já seja a `_v2` promovida).

**Tempo estimado**: 1-2 minutos (o merge é rápido; as validações são a parte mais lenta, especialmente `sanity_incidencia` e `sanity_regional`).

**Decisões embutidas**:
- **`Fix 1` (crítico)**: o `JOIN` usa `b.ano_epi = d.ano`, **não** `d.ano_epi`. O `pib_2022_2023.parquet` tem colunas `[cod_mun, ano, pib_mil_reais]`, não `ano_epi`. Usar `d.ano_epi` faria o `JOIN` falhar silenciosamente (DuckDB trataria `ano_epi` como coluna inexistente e erro).
- **`Fix 3` (importante)**: `b.* EXCLUDE (pib_mil_reais, pib_per_capita)` em vez de `* EXCLUDE (...)`. Sem o prefixo `b.`, o DuckDB pode ficar ambíguo entre `b.pib_mil_reais` e `d.pib_mil_reais` (o `pib_2223` também tem `pib_mil_reais`). O `b.` força o uso da coluna da base.
- **`pib_mil_reais`**: `COALESCE(d.pib_mil_reais, b.pib_mil_reais)` — usa o PIB novo (IBGE 2022-2023) quando disponível, mantém o antigo (SIDRA) caso contrário.
- **`pib_per_capita`**: recalculado como `(COALESCE(d.pib_mil_reais, b.pib_mil_reais) * 1000.0) / b.populacao_total`. O `* 1000` converte de milhares de reais para reais. Recalculado para **todos** os anos (não só 2022-2023), porque o PIB de 2002-2021 também pode ter vindo do SIDRA e o `pib_per_capita` original da base foi calculado em `merge_final.py` — recalcular garante consistência.
- **`pib_source`**:
  - `'sidra_5938'` se `b.pib_mil_reais IS NOT NULL AND b.ano_epi BETWEEN 2002 AND 2021`
  - `'ibge_2022_2023'` se `d.pib_mil_reais IS NOT NULL`
  - `NULL` caso contrário (2000-2001 e 2024-2025 não têm PIB)
- **`sanity_incidencia`**: usa `DISTINCT (cod_mun, ano_epi)` para população (evita contar a mesma população múltiplas vezes por semana) e filtra `populacao_total > 0` (Fix 4). O `casos_ano` também filtra `populacao_total > 0` para bater com a população.
- **`sanity_regional`**: mesma lógica, restrita a 2000-2025, com `regiao_sigla IS NOT NULL`.
- **Spot check**: verifica `pib_per_capita` de 2022 e 2023 para SP (3550308), Manaus (1302603) e POA (4314902). Imprime também os municípios sem PIB 2022-2023.

**Validações internas**:
- Row count v3 vs v2 (deve ser igual = 7.604.415)
- Casos v3 vs v2 (deve ser igual = 21.587.091)
- Schema: 80 colunas (`79 + pib_source`)
- Distribuição de `pib_source`
- `null_pib` por ano (2000-2001 e 2024-2025 devem ser 100% NULL; 2002-2023 devem ser 0% NULL)
- Spot check `pib_per_capita` para SP, Manaus, POA
- `sanity_incidencia`: incidência nacional por ano (2013-2025) — esperado 2013 ~590, 2015 ~650, 2019 ~628, 2024 ~2.829
- `sanity_regional`: gradiente regional (CO > SE > S > N > NE) — esperado CO ~726, SE ~543, S ~328, N ~216, NE ~203
- Muns sem PIB 2022-2023 (esperado: 1-2, ex: Boa Esperança do Norte)
- `pib_per_capita <= 0`: contagem (deve ser 0 após o Fix 1)

**Bugs históricos**: o cabeçalho documenta **4 correções** em v2, todas batendo com o handoff:
- **`Fix 1` (CRÍTICO)**: `JOIN` com `d.ano_epi` em vez de `d.ano`. O `pib_2022_2023.parquet` tem coluna `ano`, não `ano_epi`. Impacto: `d.pib_mil_reais` sempre NULL, `pib_per_capita` de 2022-2023 calculado com PIB antigo (de SIDRA) e população nova, gerando valores absurdos (inclusive <= 0). Detectado por `investigar_pib_zero.py`. Correção: `b.ano_epi = d.ano`.
- **`Fix 2` (CRÍTICO)**: `sanity_incidencia` e `sanity_regional` usavam `read_parquet('{table}')` em vez de `FROM {table}`. Impacto: as queries de sanity não enxergavam `base_v3` (a tabela temporária criada no merge); eram executadas contra o parquet antigo, mascarando o bug. Detectado ao revisar os resultados do `sanity_incidencia` (que mostravam os números antigos mesmo após o merge). Correção: `FROM {table}`.
- **`Fix 3` (IMPORTANTE)**: `* EXCLUDE (...)` em vez de `b.* EXCLUDE (...)`. Impacto: DuckDB ficava ambíguo entre `b.pib_mil_reais` e `d.pib_mil_reais` (o `pib_2223` também tem `pib_mil_reais`), e a query falhava ou pegava a coluna errada. Detectado ao ver o erro de "ambiguous column". Correção: `b.* EXCLUDE`.
- **`Fix 4` (MENOR)**: `casos_ano` sem filtro `populacao_total > 0`. Impacto: a incidência nacional por ano incluía casos de municípios sem população (1999-W52, 2026-W01, ou muns sem pop), inflando levemente a incidência. Detectado ao comparar com os números de referência. Correção: adicionar `populacao_total > 0` no `casos_ano`.

**Notas de uso**:
- Rodar **depois** de `fase1_pib_2022_2023.py` (o `pib_2022_2023.parquet` precisa existir).
- Rodar **antes** de `fase2b_hargreaves.py` (a Fase 2b espera 80 colunas).
- **Pergunta antes de sobrescrever** `_v3.parquet` (prompt `[s/N]`). Em `--dry-run`, não pergunta.
- A seção `validate` é a mais importante; se `pib_per_capita <= 0` aparecer, abortar e investigar (é o bug do Fix 1 voltando).
- O `sanity_incidencia` usa `DISTINCT (cod_mun, ano_epi)` para população — é a forma correta de calcular incidência nacional (sem inflar por semanas). A versão antiga (antes do Fix 2) usava `read_parquet` e mostrava os números errados.
- O `sanity_regional` compara com referências históricas (CO ~726, SE ~543, S ~328, N ~216, NE ~203). Se os números divergirem, verificar se a base ativa é a correta.
- O script não recalcula `incidencia_100k` (já vem da `merge_final.py`); só usa para sanity.
- Após a Fase 3, a base tem 80 colunas. A Fase 2b adiciona `hargreaves_calibrado` como novo valor de `eto_source` (mas não adiciona coluna).

