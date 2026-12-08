
### Pipeline original — `baixar_população_ftp.py`

**Propósito**: Baixar os arquivos `POPSBR*.zip` do FTP do DATASUS (Estimativas Populacionais do IBGE, publicadas no âmbito do POPSVS), descompactar cada ZIP e manter os `.dbf` internos. É o ponto de entrada do dataset de população.

**Entradas**:
- FTP DATASUS: `ftp.datasus.gov.br`, diretório `/dissemin/publicos/IBGE/POPSVS/`
- Arquivos: `POPSBR00.zip` a `POPSBR25.zip` (um por ano, `ANOS = range(2000, 2026)`)
- Sem argumentos de linha de comando.

**Saídas**:
- `dados_populacao_ftp/POPSBR00.zip` a `POPSBR25.zip` (~10 MB cada)
- `dados_populacao_extraidos/{ano}/*.dbf` (26 diretórios, um por ano, com o DBF extraído)
- Relatório final em stdout.

**Dependências**:
- Python: ftplib, zipfile, pathlib
- Nenhum outro script.

**Tempo estimado**: 5-15 minutos (depende da velocidade do FTP do DATASUS; ~260 MB total).

**Decisões embutidas**:
- **`ANOS = range(2000, 2026)`**: 26 anos. O POPSVS cobre 2000-2025; o ano 2025 é a projeção mais recente.
- **`sufixo = str(ano)[-2:]`**: os arquivos do DATASUS usam dois dígitos no final (`POPSBR00`, `POPSBR25`). O script deriva o sufixo do ano.
- **Pula arquivos já baixados**: `if caminho_zip.exists(): skip`. Re-executável.
- **Verifica antes de baixar**: `if nome_zip not in nomes_no_ftp` — lista o diretório do FTP e só tenta baixar o que existe. Isso evita `ftplib.error_perm` para anos sem arquivo.
- **Extração idempotente**: `destino.mkdir(exist_ok=True)` e `z.extractall(destino)` — se o `.dbf` já existe, é sobrescrito com o mesmo conteúdo.
- **`ignore_missing_memofile=True`** — não está neste script (é usado no `processar_populacao.py`), mas o `.dbf` extraído já é o que o `dbfread` vai consumir.

**Validações internas**:
- Listagem do FTP (`ftp.retrlines("LIST", ...)`) para descobrir nomes disponíveis
- `if nome_zip not in nomes_no_ftp` antes de baixar
- `try/except` ao redor do download e da extração
- Relatório final: contagem de arquivos baixados, caminhos de ZIPs e extraídos

**Bugs históricos**: nenhum documentado. O nome do script tem "ç" (`baixar_população_ftp.py`), o que pode causar problemas em terminais com encoding limitado (mesmo problema do `confirmação_readonly.py`).

**Notas de uso**:
- **O nome do arquivo tem "ç"**. Em Windows PowerShell, funciona; em `cmd.exe` com code page 850/437, pode falhar. Alternativa: chamar via `python "baixar_população_ftp.py"` (com o path completo) ou renomear.
- Rodar **antes** de `inspecionar_populacao.py` (que lê os `.dbf` extraídos) e **antes** de `processar_populacao.py` (que consolida).
- O FTP do DATASUS às vezes fica lento; se o download falhar, rodar de novo (ZIPs completos são pulados).
- Os `.dbf` extraídos vão para `dados_populacao_extraidos/{ano}/`. O `processar_populacao.py` procura por `*.dbf` dentro dessa pasta, sem assumir nome específico.

---

### Pipeline original — `processar_populacao.py`

**Propósito**: Consolidar os DBFs anuais do POPSVS em uma base longa (`cod_mun`, `ano`, `sexo`, `idade`, `pop`) e gerar três agregados: por município × ano (população total), por município × ano × sexo, e por município × ano × faixa etária (faixas compatíveis com o SINAN). É o script que produz `pop_mun_ano.parquet`, consumido pelo `merge_final.py`.

**Entradas**:
- `dados_populacao_extraidos/{ano}/*.dbf` (26 arquivos, um por ano, gerados por `baixar_população_ftp.py`)
- Sem argumentos.

**Saídas**:
- `dados_populacao_parquet/pop_brasil_2000_2025.parquet` (base longa: `cod_mun`, `ano`, `sexo`, `sexo_label`, `idade`, `faixa_etaria`, `pop`)
- `dados_populacao_parquet/pop_mun_ano.parquet` (agregado por município × ano, coluna `populacao_total`)
- `dados_populacao_parquet/pop_mun_ano_sexo.parquet` (agregado por município × ano × sexo)
- `dados_populacao_parquet/pop_mun_ano_faixa.parquet` (agregado por município × ano × faixa etária)
- Relatório final em stdout.

**Dependências**:
- Python: dbfread, pandas, pyarrow
- Requer os `.dbf` extraídos.

**Tempo estimado**: 10-20 minutos (a leitura de 26 DBFs com ~200k-500k linhas cada é o passo lento; a agregação é rápida).

**Decisões embutidas**:
- **`FAIXAS`**: 13 faixas etárias compatíveis com o SINAN: `<1`, `1-4`, `5-9`, `10-14`, `15-19`, `20-29`, `30-39`, `40-49`, `50-59`, `60-69`, `70-79`, `80+`, `Ignorado`. A compatibilidade é fundamental para o merge com o SINAN (que usa exatamente essas faixas).
- **`idade_para_faixa`**: aplicado por `df["idade"].apply(...)` — lento mas correto. `range(80, 200)` cobre idades até 199; idades maiores (raro) caem em `Ignorado`.
- **`sexo_label`**: `1` = Masculino, `2` = Feminino, resto = Ignorado. Códigos do DATASUS.
- **`cod_mun` como 7 dígitos**: `astype(str).str.strip().str.zfill(7)`. O POPSVS já usa 6 ou 7 dígitos dependendo do ano; o `zfill(7)` normaliza.
- **Leitura via `dbfread.DBF` com `load=True`**: cada arquivo é carregado inteiro em memória, porque o `dbfread` não tem streaming nativo. Em máquinas de 8 GB, um `.dbf` de 500k linhas × 5 colunas ocupa ~200 MB; 26 anos processados em sequência, com `gc.collect()` entre eles, é viável.
- **`ignore_missing_memofile=True`**: alguns `.dbf` do POPSVS têm campos memo ausentes; sem esse flag, o `dbfread` falha.
- **Consolidação**: `pd.concat(frames, ignore_index=True, sort=False)`. O `sort=False` preserva a ordem das colunas de cada ano (que é a mesma).
- **`populacao_total` como `int64`**: `base.groupby(...)["pop"].sum()`. A soma é feita por `cod_mun` e `ano`, resultando em `populacao_total`.
- **`fillna(0)` implícito**: não há `fillna` explícito no agregado; o `groupby.sum()` já ignora NaN. Se um município tem todos os valores NaN em um ano, o resultado é 0, não NaN. **Atenção**: esse comportamento é diferente do `merge_final.py`, que trata `populacao_total > 0` como condição para calcular incidência.

**Validações internas**:
- `if df is not None: frames.append(df)` — só adiciona se a leitura funcionou
- Contagem final: total de registros, municípios únicos, anos cobertos, faixas etárias
- Soma da população em 2024 e 2025 (impresso no relatório)

**Bugs históricos**: nenhum documentado no script. **Bug histórico do pipeline**: em algum momento da evolução, a população de 1999 (que não existe no POPSVS 2000-2025) foi tratada como ausente e o `merge_final.py` deixou `populacao_total` NULL para 1999-W52. O `verificar_pos_promocao.py` documenta essa expectativa: `null_pop ~0.2% (1999-W52 e 2026-W01)`.

**Notas de uso**:
- Rodar **depois** de `baixar_população_ftp.py` e **depois** de `inspecionar_populacao.py` (que confirma que os schemas são consistentes).
- Rodar **antes** de `merge_final.py` (que consome `pop_mun_ano.parquet`).
- A base longa (`pop_brasil_2000_2025.parquet`) é útil para análises por sexo e faixa etária; o `merge_final.py` só usa `pop_mun_ano.parquet`.
- O código tem um `if False else None` na linha da leitura via `pd.read_csv` — um resquício de tentativa anterior. A leitura real é via `dbfread.DBF`. **Não remover** sem revisar; o `if False` é o que evita a leitura errada.
- O script **não pergunta antes de sobrescrever** os quatro Parquets; sobrescreve direto.
- A população do POPSVS é uma **estimativa** do IBGE, não um censo. 2000, 2010 e 2022 são anos de censo (mas o POPSVS publica estimativas anuais, não os totais censitários brutos). O `02_DECISOES_E_LIMITACOES.md` deve documentar essa escolha.

---

### Pipeline original — `extrair_clima_brdwgd.R`

**Propósito**: Extrair dados climáticos diários do BR-DWGD via pacote R `brclimr` para os 5.571 municípios brasileiros, no período 2000-01-01 a 2020-07-31. Salva um Parquet por lote de 100 municípios (evita erro de memory-map no Windows) e consolida no final. É a fonte do BR-DWGD "original" (pré-Zenodo), complementar ao `baixar_brdwgd_zenodo.py`.

**Entradas**:
- `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano.parquet` (lista de municípios)
- Pacote R `brclimr` (via CRAN ou r-universe)
- Sem argumentos (configuração no topo do script).

**Saídas**:
- `DATASET CLIMA/parquets/lotes/lote_0001.parquet` a `lote_NNNN.parquet` (intermediários por lote)
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet` (consolidado, ~45M linhas)
- `DATASET CLIMA/parquets/progresso_municipios.txt` (arquivo texto de retomada)

**Dependências**:
- R: `brclimr`, `arrow`, `dplyr`, `purrr`, `furrr`, `future`
- Requer o Parquet de população (para a lista de municípios).

**Tempo estimado**: 4-12 horas (5.571 municípios × 6 indicadores × ~7.500 dias, com paralelização de ~N-1 cores; dependendo da máquina e da velocidade do servidor do brclimr).

**Decisões embutidas**:
- **`data_inicio = as.Date("2000-01-01")`, `data_fim = as.Date("2020-07-31")`**: cobre o período do BR-DWGD original (2000-2020-W31). O gap de 2020-W32 a 2024-W11 é coberto pelo Zenodo (Fase 2).
- **`indicadores <- c("tmax", "tmin", "pr", "rh", "eto", "rs")`**: seis indicadores, mesmos nomes do `brclimr`. `tmed` não é pedido porque o pipeline calcula como `(tmax + tmin) / 2`.
- **`statistics = "mean"`** para todos os indicadores: é a estatística espacial (média sobre os pixels do município). Para `pr` e `eto`, o `brclimr` retorna a **média espacial diária** (mm/dia), e o pipeline soma no tempo (semanal). Para `tmax`/`tmin`/`rh`/`rs`, a média espacial é a própria variável diária.
- **Lotes de 100 municípios**: `TAMANHO_LOTE <- 100`. O motivo é o bug de memory-map do `arrow` no Windows ao escrever Parquets muito grandes em uma única sessão paralela. Salvar em lotes e consolidar no final evita o erro.
- **Paralelização via `future::plan(multisession)`**: `n_workers <- max(1, parallel::detectCores() - 1)`. Deixa um core livre para o sistema.
- **`extrair_municipio_safe`**: wrapper que captura erros individuais e retorna `NULL`. Isso evita que um município com erro (rede, timeout, etc.) derrube o lote inteiro.
- **`extrair_municipio`**: para cada município, loop nos 6 indicadores, `tryCatch` por indicador, `Reduce(merge, by = "date", all = TRUE)`. Se algum indicador falhar, o resultado é `NULL` para aquele indicador, e o merge usa `all = TRUE` (mantém as datas dos outros).
- **Guard para data frame vazio**: `if (is.null(df_final) || nrow(df_final) == 0) return(NULL)`. Sem isso, o `merge` pode retornar 0 linhas e o `write_parquet` falha.
- **Retomada via arquivo texto**: `ARQ_PROGRESSO` acumula os códigos já processados (append). Na reinicialização, `lista_municipios <- setdiff(todos_municipios, processados)`. Os lotes já escritos são preservados.
- **Retomada de lote**: `idx_lote_inicial <- length(lotes_existentes) + 1`. Se o script foi interrompido no meio, os lotes existentes são preservados e o próximo lote começa no índice seguinte.
- **Consolidação final**: lê todos os `lote_*.parquet` com `map_dfr(read_parquet)` e salva em `dados_clima_brdwgd_diario.parquet`.
- **Encoding**: o script salva em UTF-8. O cabeçalho do arquivo tem um BOM (`\ufeff` no início), o que pode causar problemas em leitores antigos; geralmente é inofensivo.

**Validações internas**:
- `dir.create(DIR_LOTES, showWarnings = FALSE, recursive = TRUE)` — cria diretório de lotes
- `if (length(lista_municipios) == 0)` — aviso "todos processados, consolidando"
- `if (nrow(base_lote) > 0)` — só escreve lote se tiver dados
- `message` de progresso por lote
- `message` de estimativa de tempo restante
- `message` final de consolidação (total de registros, municípios únicos, período)

**Bugs históricos**: nenhum documentado no script. **Bug histórico do pipeline**: o `brclimr` em algumas versões retornava a média espacial de `pr` em mm/dia; em outras, retornava a soma espacial (mm × pixels). A escolha de `statistics = "mean"` (em vez de `"sum"`) foi validada por `testar_unidades.R` e `testar_unidades_v2.R`. Se a unidade estiver errada, `corrigir_pr_faltante_v3_geografico.py` detecta (via `pr 100% NaN` ou valores absurdos).

**Notas de uso**:
- Rodar **depois** de `processar_populacao.py` (o Parquet de população é a entrada).
- Rodar **antes** de `unificar_clima.py` (que junta BR-DWGD + NASA POWER).
- O `brclimr` precisa estar instalado. Recomendado: `install.packages("brclimr")` ou `install.packages("brclimr", repos = c("https://rfsaldanha.r-universe.dev", "https://cloud.r-project.org"))`.
- O script é **retomável**. Se cair no meio, rodar de novo: os municípios já no `progresso_municipios.txt` são pulados, e os lotes existentes são preservados.
- Em máquinas com **pouca RAM** (4 GB), o `future_map_dfr` com `n_workers = 3` (em vez de N-1) é mais seguro. Ajustar manualmente se necessário.
- O `brclimr` faz **uma requisição HTTP por município por indicador**. São 5.571 × 6 = 33.426 requisições. Em conexões lentas, o script pode demorar dias. A paralelização ajuda, mas o gargalo é a rede.
- O `brclimr` pode rate-limitar. Se muitos erros aparecerem, reduzir `n_workers`.
- A consolidação final (`map_dfr(lotes, read_parquet)`) carrega todos os lotes em memória; em máquinas de 4 GB, isso pode falhar (~45M linhas × 8 colunas = ~3 GB). Alternativa: usar `arrow::open_dataset` + `write_parquet` streaming (modificação necessária).

---

### Pipeline original — `teste_brclimr.R`

**Propósito**: Teste rápido da API do `brclimr` em 6 datas de referência (2023-12-31, 2024-01-15, 2024-03-20, 2024-04-01, 2024-12-31, 2025-01-01) para confirmar até quando o pacote cobre. Foi escrito durante o diagnóstico da cobertura temporal do BR-DWGD (o handoff antigo dizia "até 2020-07-31", mas o artigo de 2025 afirma "1961 to 2024").

**Entradas**:
- Pacote R `brclimr`
- Sem argumentos.

**Saídas**:
- Apenas stdout. Nada gravado.

**Dependências**:
- R: `brclimr`
- Nenhum outro script.

**Tempo estimado**: < 1 minuto.

**Decisões embutidas**:
- **Lista de datas**: 6 datas, três em 2023-2024 e três em 2024-2025. O objetivo é descobrir a data final real da cobertura (o handoff antigo dizia 2020-07-31; o artigo de 2025 diz 2024).
- **Município fixo**: `code_muni = 3304557` (Rio de Janeiro). Escolhido por ter dados em qualquer versão do BR-DWGD.
- **`indicator = "tmax"`, `statistics = "mean"`**: o indicador mais estável. O objetivo não é extrair dados, é testar a API.
- **`fetch_data` com `tryCatch`**: retorna "OK" se a requisição funciona e retorna dados; "VAZIO" se retorna 0 linhas; "ERRO: ..." se falha.
- **Verificação de existência de `fetch_data`**: `if (!exists("fetch_data", where = "package:brclimr"))`. Se a versão do `brclimr` não expõe `fetch_data` (versões antigas), o script aborta com `quit(status = 1)`. Isso é importante porque a API do `brclimr` mudou entre versões.

**Validações internas**:
- `exists("fetch_data", where = "package:brclimr")` — aborta se não existir
- `tryCatch` em cada chamada de `fetch_data`
- Impressão do resultado por data

**Bugs históricos**: nenhum no próprio script. **Foi a ferramenta que documentou que o `brclimr` cobre até 2024-03-20 (data do Zenodo BR-DWGD v2) e não até 2020-07-31 como o handoff antigo dizia.** Também revelou que 2024-04-01 em diante retorna "VAZIO" (sem dados), o que justifica a Fase 2 (Zenodo) e a Fase 2b (Hargreaves).

**Notas de uso**:
- Rodar antes de planejar a Fase 2. Se `brclimr` retornar "OK" para 2024-03-20, o gap real começa depois dessa data.
- O script imprime `[ERRO] fetch_data() NAO existe nesta versao do brclimr.` se a API mudou. Nesse caso, usar `verificar_fontes_v2.py` (que tem fallback para GitHub/PDF).
- Não confundir com `testar_unidades.R`/`testar_unidades_v2.R` (que testam unidades, não cobertura temporal).

---

### Pipeline original — `testar_unidades_v2.R`

**Propósito**: Testar as **unidades** do BR-DWGD via `brclimr` comparando `statistics = "mean"` e `statistics = "count"` para `pr` e `eto`, em três municípios de referência (SP, Manaus, POA). Foi escrito para resolver a ambiguidade entre "média espacial diária" (mm/dia) e "soma espacial" (mm × pixels) que o `brclimr` pode retornar dependendo da versão.

**Entradas**:
- Pacote R `brclimr`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- R: `brclimr`
- Nenhum outro script.

**Tempo estimado**: < 1 minuto.

**Decisões embutidas**:
- **`statistics = "mean"`** para `pr` e `eto`: essa é a hipótese correta (média espacial). Se a mediana de `pr_mean` em janeiro/2020 for 5-15 mm/dia, a hipótese está confirmada.
- **`statistics = "count"`**: hipótese alternativa. Se `pr_count` for 10-50 (número de pixels do município), confirma que o `mean` é média espacial (não há como ser "soma de pixels" sem `count`).
- **3 municípios de referência**: SP (3550308), Manaus (1302603), POA (4314902). Mesmos do `verificar_names_e_muns.py`.
- **Janeiro/2020**: período com chuva conhecida (SP ~280 mm, Manaus ~260 mm, POA ~110 mm).
- **`median` e `sum`** de `pr_mean` e `eto_mean`: a mediana diária é o indicador mais robusto para checar unidade. A soma mensal confirma a ordem de grandeza.

**Validações internas**:
- `tryCatch` no `fetch_data` com `statistics = "count"` (retorna "não disponível" se a versão do `brclimr` não suporta)
- Impressão de mediana/soma para cada município e cada estatística
- Bloco final de "REFERÊNCIAS" com os critérios de decisão:
  - `pr_mean` mediana ≈ 5-15 mm/dia → CORRETO
  - `pr_mean` ≈ 50-200 mm/dia → ainda com problema (soma espacial)
  - `pr_count` ≈ 10-50 → hipótese de soma espacial confirmada

**Bugs históricos**: nenhum no próprio script. **Foi a ferramenta que confirmou que `statistics = "mean"` é o correto para `pr` e `eto`** no `brclimr`. A escolha do `extrair_clima_brdwgd.R` (que usa `statistics = "mean"` para todos os indicadores) foi validada por este script.

**Notas de uso**:
- Rodar **antes** de `extrair_clima_brdwgd.R` para confirmar a unidade.
- A saída do script é diagnóstica; os critérios de decisão estão no bloco final.
- Se `pr_mean` mediana estiver muito alta (> 50 mm/dia), o `brclimr` está retornando soma espacial, e o `extrair_clima_brdwgd.R` precisa mudar para `statistics = "mean"` com pós-processamento (dividir pelo número de pixels, que vem do `pr_count`). **Não foi o caso** neste projeto.
- O script não confirma a unidade de `tmax`/`tmin`/`rh`/`rs` (que são sempre médias espaciais, sem ambiguidade); foca em `pr` e `eto`, que são os que mudam entre versões.
- A escolha de janeiro/2020 é porque é o período com dados no BR-DWGD original (2000-2020-W31) e com referência INMET pública.

