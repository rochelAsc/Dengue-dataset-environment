
### Pipeline original — `baixar_nasa_power.py`

**Propósito**: Baixar dados climáticos diários do NASA POWER para todos os municípios brasileiros, no período 2020-08-01 a 2025-12-31, para preencher o gap do BR-DWGD a partir de 2020-W32. Também gera o `municipios_coords.csv` (lat/lon), usado pelo `retry_nasa_power.py`, `corrigir_pr_faltante_v3_geografico.py` e `fase2b_hargreaves.py`.

**Entradas**:
- Coordenadas dos municípios: `https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/main/csv/municipios.csv` (baixado uma vez, cacheado em `municipios_coords.csv`)
- API NASA POWER: `https://power.larc.nasa.gov/api/temporal/daily/point`
- Sem argumentos.

**Saídas**:
- `DATASET CLIMA/parquets/municipios_coords.csv` (colunas: `cod_mun`, `lat`, `lon`; ~5.571 linhas)
- `DATASET CLIMA/parquets/dados_clima_nasa_diario.parquet` (colunas: `cod_mun`, `date`, `tmax`, `tmin`, `pr`, `rh`, `eto`, `rs`; `eto` sempre NaN — NASA POWER não fornece ETo)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas, numpy, concurrent.futures, tqdm
- Nenhum outro script.

**Tempo estimado**: 4-12 horas (5.571 municípios × 1 requisição cada, com 10 workers em paralelo, cada requisição levando 5-60s; a NASA POWER limita a ~10 req/min por IP em alguns períodos).

**Decisões embutidas**:
- **`START = "20200801"`, `END = "20251231"`**: começa em 2020-08-01 (início do gap BR-DWGD) e vai até 2025-12-31 (fim do horizonte do projeto).
- **`PARAMS = "PRECTOTCORR,T2M_MAX,T2M_MIN,RH2M,ALLSKY_SFC_SW_DWN"`**: cinco variáveis. `PRECTOTCORR` = precipitação corrigida; `T2M_MAX`/`T2M_MIN` = temperatura a 2m; `RH2M` = umidade relativa; `ALLSKY_SFC_SW_DWN` = radiação solar de onda curta. **`eto` não é pedido** porque NASA POWER não publica ETo diretamente (será preenchido pelo Hargreaves na Fase 2b).
- **`COMMUNITY = "AG"`**: comunidade Agroclimatology, que tem os parâmetros corrigidos para agricultura (PRECTOTCORR é o corrigido).
- **`MAX_WORKERS = 10`**: paralelismo de 10. A NASA POWER limita por IP; 10 workers é o limite prático antes de receber 429.
- **`RETRY = 3`**: 3 tentativas por município, com backoff exponencial (`time.sleep(2 ** tentativa)`).
- **`TIMEOUT = 60`**: 60s por requisição (a API pode ser lenta para 5 anos de dados).
- **Renomeação**: `PRECTOTCORR` → `pr`, `T2M_MAX` → `tmax`, `T2M_MIN` → `tmin`, `RH2M` → `rh`, `ALLSKY_SFC_SW_DWN` → `rs`. Esses nomes são os que o resto do pipeline espera.
- **`-999` → NaN**: o NASA POWER usa `-999` como sentinela para "sem dado"; o script substitui por NaN.
- **`eto` = NaN**: adiciona a coluna `eto` com NaN, para manter o schema compatível com o BR-DWGD.
- **Sem retomada**: o script **não** pula municípios já baixados; se cair, rebaixa tudo. A retomada é feita pelo `retry_nasa_power.py`.

**Validações internas**:
- `obter_coordenadas`: verifica se `municipios_coords.csv` já existe (cache) e, se sim, usa; senão, baixa do GitHub.
- `cod_mun` como 7 dígitos via `.str.zfill(7)`.
- `df.dropna(subset=["date"])` — remove datas inválidas.
- `try/except` no `requests.get` com backoff.
- `try/except` no `data["properties"]["parameter"]` (retorna `None` se o JSON não tiver o formato esperado).
- Relatório final: total de registros, municípios, período, falhas, % de NaN por variável.
- `if not frames: print("❌ Nenhum dado foi baixado.") return` — aborta se tudo falhou.

**Bugs históricos**: nenhum documentado no script. **Bug histórico do pipeline**: o NASA POWER tem um limite de requisições por minuto; com 10 workers, é comum receber 429 e o script **não trata 429** (só `raise_for_status`, que falha). O `retry_nasa_power.py` foi escrito justamente para resolver isso, com `SLEEP_PER_WORKER = 8` (rate limiting explícito) e tratamento de 429.

**Notas de uso**:
- Rodar **depois** de `extrair_clima_brdwgd.R` (que gera o BR-DWGD original até 2020-07-31).
- Rodar **antes** de `retry_nasa_power.py` (que preenche os faltantes).
- O script pode falhar em municípios individuais; o `retry_nasa_power.py` retoma.
- **Não** é idempotente: se rodar de novo, rebaixa tudo (não pula existentes). Para evitar, mover `dados_clima_nasa_diario.parquet` para backup antes de re-rodar.
- A NASA POWER às vezes retorna `-999` para dias específicos (e.g. dados ausentes); o script substitui por NaN, e a agregação semanal propaga.
- O `municipios_coords.csv` gerado aqui é **reutilizado** por `fase2b_hargreaves.py` (para calcular `Ra` por latitude) e por `corrigir_pr_faltante_v3_geografico.py` (para haversine). Não deletar.
- Em conexões lentas, considerar reduzir `MAX_WORKERS` para 5 (a NASA POWER agradece).

---

### Pipeline original — `retry_nasa_power.py`

**Propósito**: Baixar os municípios faltantes no `dados_clima_nasa_diario.parquet` (os que falharam na primeira tentativa do `baixar_nasa_power.py`), com rate limiting explícito (`SLEEP_PER_WORKER = 8`), tratamento de 429, checkpoint a cada 50 municípios e retomada. Salva em `dados_clima_nasa_retry.parquet`, que é concatenado ao original pelo `unificar_clima.py`.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_nasa_diario.parquet` (para identificar os municípios já baixados)
- `municipios_coords.csv` (lat/lon)
- `nasa_retry_progresso.txt` (opcional; arquivo texto de retomada)
- Sem argumentos.

**Saídas**:
- `DATASET CLIMA/parquets/dados_clima_nasa_retry.parquet` (colunas iguais ao `nasa_diario`)
- `DATASET CLIMA/parquets/nasa_retry_progresso.txt` (append a cada município processado)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas, numpy, concurrent.futures, tqdm
- Requer o `nasa_diario.parquet` e o `municipios_coords.csv` (gerados por `baixar_nasa_power.py`).

**Tempo estimado**: 1-3 horas (depende de quantos faltantes; o `baixar_nasa_power.py` tipicamente falha em 700-1.000 municípios, e o retry processa ~30/min com 4 workers × 8s).

**Decisões embutidas**:
- **`WORKERS = 4`** (reduzido de 10): menos paralelismo, para não bater no rate limit.
- **`SLEEP_PER_WORKER = 8`**: 8s entre requisições por worker. Com 4 workers, isso dá `4 × 60/8 = 30 req/min`, que é o limite seguro da NASA POWER.
- **`RETRY = 5`**: 5 tentativas por município (mais que as 3 do script original).
- **Tratamento de 429**: `if resp.status_code == 429: time.sleep(90); continue`. Espera 90s e tenta de novo, em vez de desistir.
- **`TIMEOUT = 180`**: 3 min por requisição (mais generoso que o original).
- **Retomada via arquivo texto**: `nasa_retry_progresso.txt` acumula os códigos já processados (append). Na reinicialização, `faltantes = faltantes[~faltantes["cod_mun"].isin(processados)]`. Isso permite retomar sem reprocessar.
- **Checkpoint a cada 50 municípios**: `if i % 50 == 0: pd.concat(frames_retry).to_parquet(...)`. Se cair no meio, o retry tem dados parciais (mas o `nasa_retry_progresso.txt` garante que os já processados são pulados).
- **Estimativa de tempo**: `throughput = WORKERS / (SLEEP_PER_WORKER + 6)` — assume 6s de latência por requisição. `min_estimado = len(faltantes) / throughput / 60`. Impresso antes de começar.
- **Identificação de faltantes**: `existente = pd.read_parquet(ARQ_EXISTENTE, columns=["cod_mun"])`; `ja_baixados = set(existente["cod_mun"].unique())`; `faltantes = coords[~coords["cod_mun"].isin(ja_baixados)]`. Note que **não há distinção** entre "município que falhou" e "município que não foi tentado"; todos os que não estão no parquet são retentados.
- **Sem prompt de confirmação**: não pergunta antes de sobrescrever o `nasa_retry.parquet`; sobrescreve direto.

**Validações internas**:
- `if len(faltantes) == 0: print("Todos já processados.") return` — aborta se não há nada a fazer
- `try/except` no `future.result()`
- Checkpoint a cada 50
- Relatório final: total de registros, municípios, falhas finais, primeiros 20 códigos de falha

**Bugs históricos**: nenhum documentado no script. **Foi escrito para resolver o bug do `baixar_nasa_power.py`**: sem tratamento de 429 e sem rate limiting, o script original recebia muitos 429 e falhava em ~700-1.000 municípios.

**Notas de uso**:
- Rodar **depois** de `baixar_nasa_power.py` e **antes** de `unificar_clima.py`.
- Se o `nasa_retry_progresso.txt` tiver códigos de uma execução anterior, eles são pulados. Para reprocessar um município, remover a linha do arquivo.
- O checkpoint a cada 50 municípios pode ser custoso em termos de I/O; em conexões rápidas, aumentar para 100.
- O script **não pergunta antes de sobrescrever** o `nasa_retry.parquet`; sobrescreve direto.
- Se após o retry ainda houver falhas, o `unificar_clima.py` vai lidar com os NaN (ficarão NaN em `pr`/`tmax`/etc. e serão imputados por `corrigir_pr_faltante_v3_geografico.py` para `pr`, ou ficarão NaN para as demais).
- A estimativa de tempo (`~6s latência`) é otimista; em conexões lentas, o tempo real pode ser 2-3x maior.

---

### Pipeline original — `unificar_clima.py`

**Propósito**: Unificar o BR-DWGD original (2000-01-01 a 2020-07-31, gerado por `extrair_clima_brdwgd.R`) com o NASA POWER original (`dados_clima_nasa_diario.parquet`) e o retry (`dados_clima_nasa_retry.parquet`), aplicando um corte em 2020-08-01. Resultado: `dados_clima_diario_unificado.parquet`, que é a entrada do `agregar_clima_semanal_v2.py`.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet`
- `DATASET CLIMA/parquets/dados_clima_nasa_diario.parquet`
- `DATASET CLIMA/parquets/dados_clima_nasa_retry.parquet`
- Sem argumentos.

**Saídas**:
- `DATASET CLIMA/parquets/dados_clima_diario_unificado.parquet` (colunas: `cod_mun`, `date`, `tmax`, `tmin`, `pr`, `rh`, `eto`, `rs`)
- Relatório final em stdout.

**Dependências**:
- Python: pandas, numpy
- Requer os três Parquets de entrada.

**Tempo estimado**: 5-10 minutos (concatenação e ordenação de ~45M linhas).

**Decisões embutidas**:
- **`corte = pd.Timestamp("2020-08-01")`**: ponto de corte entre BR-DWGD e NASA POWER. Antes de 2020-08-01: BR-DWGD. A partir de 2020-08-01: NASA POWER. Isso reflete a cobertura real do BR-DWGD original (até 2020-07-31) e a necessidade de complementar com NASA a partir de 2020-08.
- **`cols = ["cod_mun", "date", "tmax", "tmin", "pr", "rh", "eto", "rs"]`**: apenas as colunas usadas; descarta colunas extras que possam existir nos Parquets de entrada.
- **`pd.concat([br[br["date"] < corte], nasa[nasa["date"] >= corte]])`**: seleção por data, não por `drop_duplicates`. Isso evita que dados do BR-DWGD após o corte (que existem, mas são "futuros" na lógica do pipeline) sejam usados.
- **`nasa = pd.concat([nasa_orig, nasa_retry])` + `drop_duplicates(["cod_mun", "date"])`**: junta os dois NASA (o retry só baixou os faltantes, então não deve haver overlap; o `drop_duplicates` é defensivo).
- **`unificado.sort_values(["cod_mun", "date"])`**: ordena por município e data, o que é importante para a agregação semanal (`groupby` + `shift`).
- **`compression="snappy"`**: compressão rápida e razoável.
- **Sem prompt**: sobrescreve `dados_clima_diario_unificado.parquet` direto.

**Validações internas**:
- Impressão do total de registros, municípios, período
- `pos = unificado[unificado["date"] >= corte]`; `muns_pos = pos.groupby("cod_mun").size()`; imprime municípios com dados pós-2020 e sem dados pós-2020
- Dias por município (pós-2020): min, mediana, max
- **Não** valida que o total de municípios é 5.571 (só imprime)

**Bugs históricos**: nenhum documentado no script. **Bug histórico do pipeline**: antes de `corrigir_pr_faltante_v3_geografico.py`, alguns municípios ficavam com `pr` 100% NaN porque o `brclimr` (no `extrair_clima_brdwgd.R`) falhava em retornar `pr` para eles. O `unificar_clima.py` apenas propaga esses NaN; a correção vem depois.

**Notas de uso**:
- Rodar **depois** de `extrair_clima_brdwgd.R`, `baixar_nasa_power.py` e `retry_nasa_power.py`.
- Rodar **antes** de `agregar_clima_semanal_v2.py`.
- O corte em 2020-08-01 é **manual** (não é derivado do BR-DWGD); se o BR-DWGD for re-baixado com cobertura diferente (e.g. via Zenodo, que cobre 2020-08 a 2024-03), o corte precisa ser reavaliado. Na Fase 2, o `fase2_merge_brdwgd.py` substitui 2020-08-01 a 2024-03-16 pelos dados do Zenodo, mantendo o NASA POWER como fallback para células sem dado BR-DWGD.
- O script **não** valida que os schemas dos três Parquets são compatíveis; assume que são (mesmas colunas). Se o `brclimr` ou o NASA POWER mudarem o esquema, a concatenação pode falhar ou gerar NaN em colunas ausentes.
- O `dados_clima_nasa_retry.parquet` é opcional (se não existir, o script falha com `FileNotFoundError`); nesse caso, rodar `retry_nasa_power.py` primeiro ou criar um Parquet vazio com as colunas esperadas.

---

### Pipeline original — `agregar_clima_semanal_v2.py`

**Propósito**: Agregar o clima diário unificado (BR-DWGD + NASA POWER) em semanas epidemiológicas CDC/MMWR (Thursday-based), calcular as variáveis derivadas (`tmed_mean`), preservar NaN via `min_count=1`, criar os lags de 1 a 4 semanas, e salvar `dados_clima_semanal.parquet`. É a versão final (v2), que corrige o cálculo CDC da v1 e evita o "0 falso" em semanas sem dado.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_diario_unificado.parquet`
- Sem argumentos.

**Saídas**:
- `DATASET CLIMA/parquets/dados_clima_semanal.parquet` (colunas: `cod_mun`, `ano_epi`, `sem_epi`, `tmax_mean`, `tmin_mean`, `tmed_mean`, `pr_sum`, `rh_mean`, `eto_sum`, `rs_mean`, `n_dias`, `n_dias_tmax`, `n_dias_pr`, mais os lags de 1 a 4 para `tmax_mean`, `tmin_mean`, `tmed_mean`, `pr_sum`, `rh_mean`, `eto_sum`)
- Relatório final em stdout.

**Dependências**:
- Python: pandas, numpy
- Requer o `dados_clima_diario_unificado.parquet`.

**Tempo estimado**: 5-15 minutos (agregação de ~45M linhas diárias em ~7,5M semanais, com criação de lags).

**Decisões embutidas**:
- **`cdc_epiweek` Thursday-based**: a semana vai de domingo a sábado, e a quinta-feira da semana define o `ano_epi` (regra CDC/MMWR). A v1 do script usava uma lógica diferente (sábado-based), que gerava `sem_epi=0` para datas de transição. A v2 corrige.
- **`validar_cdc`**: roda 9 datas de referência antes de aplicar ao dataset. Asserta `(sem == 0).sum() == 0` e `(sem > 53).sum() == 0`. Se falhar, o script aborta.
- **`soma_com_nan`**: `serie.sum(min_count=1)`. Isso preserva NaN quando todos os valores são NaN; sem `min_count=1`, o pandas retornaria 0, o que mascararia semanas sem dado. Isso é fundamental: uma semana sem `pr` não é uma semana com 0 mm.
- **`agg`**: `tmax_mean` (mean), `tmin_mean` (mean), `pr_sum` (sum com min_count=1), `rh_mean` (mean), `eto_sum` (sum com min_count=1), `rs_mean` (mean), `n_dias` (count de `date`), `n_dias_tmax` (count de `tmax`), `n_dias_pr` (count de `pr`). As colunas `n_dias_*` são controle de qualidade.
- **`tmed_mean = (tmax_mean + tmin_mean) / 2`**: calculado após a agregação. Se um dos dois for NaN, `tmed_mean` é NaN.
- **Lags por `cod_mun`**: `agg.groupby("cod_mun")[var].shift(lag)`. A ordenação por `["cod_mun", "ano_epi", "sem_epi"]` é feita antes, para garantir que o shift está na ordem correta.
- **`n_dias < 7`**: semanas com menos de 7 dias de dado são mantidas (não filtradas), mas o script imprime a contagem. A decisão de filtrar (ou não) fica para o merge.
- **Cobertura por período**: imprime a % de preenchimento por variável, separando 2000-2020 (BR-DWGD) e 2021-2025 (NASA). Isso ajuda a calibrar expectativas.
- **Sem prompt**: sobrescreve `dados_clima_semanal.parquet` direto.

**Validações internas**:
- `validar_cdc`: 9 datas, asserta `sem_epi` em [1, 53] e sem 0
- Distribuição de `sem_epi`: min, max, contagem de 0
- `n_dias`, `n_dias_tmax`, `n_dias_pr`: min, mediana, max
- Contagem de semanas com `n_dias < 7` e com `n_dias_tmax == 0`
- Cobertura semanal por período (BR-DWGD vs NASA)
- Sanidade 1100015 em jan/2000 e jan/2024
- Duplicatas em `(cod_mun, ano_epi, sem_epi)` (deve ser 0)

**Bugs históricos**: **a v2 corrige bugs da v1** (não documentados no código, mas inferidos):
- **Bug CDC**: a v1 usava `saturday = dates + pd.to_timedelta(6 - dow_cdc)` e calculava o primeiro sábado do ano; isso gerava `sem_epi=0` em algumas datas de transição (e.g. 2000-01-01, que é sábado e pertence à semana 52 de 1999). A v2 usa a quinta-feira para definir o `ano_epi` e o primeiro sábado do ano é calculado com ajuste de uma semana se 1º de janeiro é quinta/sexta/sábado.
- **Bug "0 falso"**: a v1 usava `sum()` sem `min_count=1`, o que transformava semanas sem `pr` em 0 mm. A v2 usa `soma_com_nan` com `min_count=1`.
- **Bug de cobertura**: a v1 não separava BR-DWGD e NASA no relatório de cobertura, o que mascarava o gap de 2020-2021. A v2 separa.

**Notas de uso**:
- Rodar **depois** de `unificar_clima.py`.
- Rodar **antes** de `merge_final.py` (que consome `dados_clima_semanal.parquet`).
- O `validar_cdc` deve passar antes de qualquer coisa; se falhar, o problema está na implementação, não nos dados.
- A `soma_com_nan` é o ponto mais importante: sem ela, `pr_sum=0` e `eto_sum=0` apareceriam em semanas sem dado, e o `merge_final.py` propagaria isso como se fosse chuva/evaporação real.
- A seção de cobertura por período é útil para confirmar que a transição BR-DWGD → NASA está no lugar certo (2021+, na prática 2020-W32+).
- O script **não pergunta antes de sobrescrever**; sobrescreve direto.
- A contagem de duplicatas no final é uma validação barata e importante; se aparecer > 0, o `groupby` está errado.

---

### Pipeline original — `backfill_clima_faltantes.py`

**Propósito**: Preencher os 6 municípios que não têm cobertura no BR-DWGD (desmembrados após 2000, sem série histórica no produto) com o clima do município-mãe (do qual foram desmembrados). É uma imputação por ancestralidade administrativa, documentada no `02_DECISOES_E_LIMITACOES.md`.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet`
- Sem argumentos.

**Saídas**:
- `dados_clima_brdwgd_diario.parquet` (sobrescrito, com as linhas dos 6 municípios adicionadas)
- Backup `dados_clima_brdwgd_diario.parquet.bak` (criado na primeira execução)
- Relatório final em stdout.

**Dependências**:
- Python: pandas, pyarrow
- Requer o `brdwgd_diario.parquet` (do `extrair_clima_brdwgd.R`).

**Tempo estimado**: 2-5 minutos (cópia de ~5.571 × 7.500 linhas + concatenação).

**Decisões embutidas**:
- **`MAPA_FILHO_MAE`**: os 6 municípios desmembrados e suas mães:
  - `1504752` (Mojuí dos Campos/PA) ← `1506807` (Santarém/PA)
  - `4212650` (Pescaria Brava/SC) ← `4209409` (Laguna/SC)
  - `4220000` (Balneário Rincão/SC) ← `4207007` (Içara/SC)
  - `4314548` (Pinto Bandeira/RS) ← `4302105` (Bento Gonçalves/RS)
  - `5006275` (Paraíso das Águas/MS) ← `5003256` (Costa Rica/MS)
  - `5101837` (Boa Esperança do Norte/MT) ← `5107925` (Sorriso/MT)
  Esses 6 municípios foram criados após 2000 e não têm série no BR-DWGD original. A escolha da mãe segue a divisão administrativa do IBGE.
- **Backup `.parquet.bak`**: criado na primeira execução; não sobrescreve se já existe. Isso permite reverter se a imputação estiver errada.
- **`linhas_mae["cod_mun"] = filho`**: replica **todas** as linhas da mãe, mudando só o `cod_mun`. Isso significa que o clima do filho é **idêntico** ao da mãe em todas as datas. A justificativa é que o filho é geograficamente próximo da mãe e a série do BR-DWGD (grade de ~0.1°) não distingue os dois.
- **`pd.concat([clima, replicas_df])`**: adiciona as réplicas ao final; depois `sort_values(["cod_mun", "date"])` para manter a ordem.
- **Sem prompt**: sobrescreve o diário direto (mas cria backup antes).

**Validações internas**:
- `if not backup.exists(): clima.to_parquet(backup)` — cria backup na primeira execução
- `if linhas_mae.empty: print(f"Mãe {mae} não encontrada para filho {filho}") continue` — pula se a mãe não existe
- Relatório final: total de linhas adicionadas, total final, municípios
- Verificação final: `faltantes_apos = set(MAPA_FILHO_MAE.keys()) - set(clima_final["cod_mun"].unique())`; se vazio, imprime "✓ Todos os 6 municípios foram preenchidos"

**Bugs históricos**: nenhum documentado no script. **Foi escrito para resolver um gap conhecido**: os 6 municípios não têm dados no BR-DWGD original porque foram criados após 2000. Sem o backfill, eles ficariam com `clima_source='nasa_power'` e `n_dias_tmax=0` no período 2000-2020.

**Notas de uso**:
- Rodar **depois** de `extrair_clima_brdwgd.R` (para ter o diário BR-DWGD) e **antes** de `unificar_clima.py`.
- O backup `.parquet.bak` deve ser mantido para reverter se necessário.
- **A imputação é imprecisa**: o clima do filho é uma cópia exata da mãe. Em municípios com relevo ou microclima distinto, isso pode introduzir viés. A decisão está documentada no `02_DECISOES_E_LIMITACOES.md`.
- O script **não pergunta antes de sobrescrever** o diário; sobrescreve direto (com backup).
- Se rodar de novo, os 6 municípios já estarão no arquivo; o script detecta (`if linhas_mae.empty` não ajuda aqui, porque as linhas existem) e **duplica** as linhas. **Não rodar duas vezes** sem restaurar o backup.
- Os 6 municípios aparecem em `fase2_merge_brdwgd.py` como `EXCLUDE_MUNS`? **Não** — o `EXCLUDE_MUNS` do `fase2_merge_brdwgd.py` contém apenas `(4300001, 4300002)` (extintos), e os 6 são tratados como `missing_brdwgd_gap` (ficam com NASA). Mas o backfill é do período BR-DWGD **original** (2000-2020), então o `fase2` não interfere.

---

### Pipeline original — `corrigir_pr_faltante_v3_geografico.py`

**Propósito**: Corrigir os municípios com `pr` 100% NaN no BR-DWGD diário, imputando pelo **vizinho geográfico real** (distância haversine), usando a mesma UF como filtro. É a v3 do script de correção; a v1 e v2 usavam proximidade de código IBGE (proxy grosseiro), e a v3 usa coordenadas. Também gera `mapa_imputacao_pr.csv` para documentação.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet`
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet.bak2` (backup, criado pela v1 ou v2)
- Coordenadas: `https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/main/csv/municipios.csv`
- Sem argumentos.

**Saídas**:
- `dados_clima_brdwgd_diario.parquet` (sobrescrito, com `pr` imputado)
- `DATASET CLIMA/parquets/mapa_imputacao_pr.csv` (colunas: `cod_faltante`, `cod_vizinho`)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas, numpy
- Requer o backup `.bak2` (se não existir, o script aborta).

**Tempo estimado**: 5-15 minutos (leitura do diário, cálculo de haversine para os faltantes, imputação, escrita).

**Decisões embutidas**:
- **Restaura do backup `.bak2` antes de aplicar**: `df = pd.read_parquet(BACKUP)`. Isso garante que a imputação é sempre aplicada sobre o estado **original**, não sobre uma versão já imputada. Se o `.bak2` não existe, o script aborta (não cria backup automaticamente).
- **`haversine`**: distância em km entre dois pontos geográficos. Implementação padrão (R = 6371 km).
- **Filtro por UF**: `candidatos_uf = [c for c in validos if c.startswith(uf)]`. Se não houver candidatos na mesma UF, usa qualquer UF (fallback).
- **Vizinho mais próximo**: `idx_min = np.argmin(dists); vizinho = candidatos_uf[idx_min]`. O vizinho é o município com `pr` válido mais próximo geograficamente.
- **Imputação só de `pr`**: `df.loc[cod, "pr"] = pr_alinhado.values`. As demais colunas (`tmax`, `tmin`, `rh`, `eto`, `rs`) **não são tocadas**. Isso é importante: se o município tem `pr` NaN mas `tmax` válido, o `tmax` é preservado.
- **`pr_vizinho.reindex(df.loc[cod].index)`**: alinha por data. Assume que o vizinho tem a mesma grade de datas do faltante; se não tiver, os dias ausentes ficam NaN.
- **`mapa_imputacao_pr.csv`**: salvo com `cod_faltante` e `cod_vizinho`, para documentação no artigo.
- **Sem prompt**: sobrescreve o diário direto (mas restaurou do backup).

**Validações internas**:
- `if not BACKUP.exists(): print(f"✗ Backup não encontrado"); return` — aborta se não há backup
- `if cod not in coords_idx.index: print(f"⚠ {cod}: sem coordenada"); continue` — pula faltante sem coordenada
- `try/except` na imputação por município
- Validação final: total de registros, municípios, % de NaN em `pr` (deve ser 0 nos faltantes), % de NaN nas demais colunas (não deve ter piorado)
- Amostra 1100015 em jan/2000 (que era o caso de teste)

**Bugs históricos**: **é a v3, que corrige imprecisões das v1 e v2:**
- **v1** (`corrigir_pr_faltante.py`): imputava pelo código IBGE mais próximo (proxy grosseiro) e **removia as linhas NaN** antes de imputar (o que mudava o número de linhas por município). A v1 também tentava re-extrair do `brclimr` (que não tem wrapper Python), o que falhava.
- **v2** (`corrigir_pr_faltante_v2.py`): imputava pelo código IBGE mais próximo **na mesma UF**, sem remover linhas. Ainda era proxy grosseiro.
- **v3**: usa haversine com coordenadas reais; restaura do backup antes de imputar; salva o mapa de imputação.

**Notas de uso**:
- Rodar **depois** de `backfill_clima_faltantes.py` (que adiciona os 6 municípios) e **antes** de `unificar_clima.py`.
- O backup `.bak2` deve existir (criado pela v1 ou v2). Se não existir, rodar `corrigir_pr_faltante.py` uma vez para criá-lo, ou copiar manualmente o `.parquet` para `.parquet.bak2`.
- **A imputação é espacial**: o `pr` do faltante é o `pr` do vizinho mais próximo. Isso preserva a ordem de grandeza, mas não a variabilidade local. Documentar como limitação no `02_DECISOES_E_LIMITACOES.md`.
- O script **não pergunta antes de sobrescrever**; sobrescreve direto (mas restaurou do backup).
- **Não rodar duas vezes** sem restaurar o backup, senão a imputação é reaplicada sobre uma versão já imputada (idempotente na prática, porque restaura do `.bak2` antes, mas o `mapa_imputacao_pr.csv` é sobrescrito).
- O `mapa_imputacao_pr.csv` é útil para o artigo: lista quais municípios foram imputados e de quem.

