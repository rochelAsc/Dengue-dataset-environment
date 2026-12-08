
### Pipeline SINAN — `extract_sinan_dengue.py`

**Propósito**: Baixar os microdados brutos do SINAN Dengue (2000-2025) do FTP do DATASUS em formato `.dbc` e consolidá-los em um único Parquet. É o ponto de entrada do pipeline SINAN; substitui o `baixar_sinan_ftp.py` original (não localizado no disco). O download usa `ftplib` puro (sem PySUS no download); a leitura local usa PySUS como primeira opção (com fallback para `pysus.api.extensions.DBC`).

**Entradas**:
- FTP DATASUS: `ftp.datasus.gov.br`, diretório `/dissemin/publicos/SINAN/DADOS/FINAIS/`
- Arquivos: `DENGBR00.dbc` a `DENGBR25.dbc` (um por ano, `ANOS = range(2000, 2026)`)
- Sem argumentos de linha de comando.

**Saídas**:
- `dados_sinan_dengue_ftp/DENGBR00.dbc` a `DENGBR25.dbc` (~1.3 GB total)
- `dados_sinan_dengue_ftp/sinan_dengue_2000_2025.parquet` (consolidado; schema variável conforme os anos)
- Relatório final em stdout (arquivos processados, total de registros, colunas, anos).

**Dependências**:
- Python: ftplib, pandas, PySUS (em versão específica; a API mudou entre versões — ver Notas), `pysus.api.extensions.DBC` (fallback)
- Nenhum outro script do pipeline.

**Tempo estimado**: 30-90 minutos (depende da velocidade do FTP do DATASUS; ~1.3 GB a 1-5 MB/s).

**Decisões embutidas**:
- **FTP direto, sem PySUS**: o download usa `ftplib.FTP` com login anônimo, em vez de `pysus.ftp.sinan(...)`. A decisão foi tomada porque a API de FTP do PySUS mudou entre versões (a v2 removeu `pysus.ftp.sinan`) e o FTP direto é mais estável.
- **`ANOS = range(2000, 2026)`**: 26 anos de 2000 a 2025. O primeiro ano do SINAN Dengue com microdados públicos é 2000; 2025 é o último ano com dados (provisórios).
- **Pula arquivos já baixados**: `if caminho_local.exists(): skip`. Isso torna o script re-executável sem rebaixar tudo.
- **Não pergunta antes de baixar**: o download é idempotente (arquivos existentes são pulados), então não há prompt.
- **Leitura com dois fallbacks**: `if hasattr(pysus, "read_dbc")` → usa `pysus.read_dbc`; senão tenta `pysus.api.extensions.DBC(...).load()`. A decisão foi necessária porque a API do PySUS mudou (a v1 tinha `pysus.read_dbc`; a v2 moveu para `DBC`).
- **Coluna `ano_arquivo`**: adicionada ao final de cada DataFrame, extraída do nome do arquivo (`int(caminho.stem[-2:]) + 2000`). Essa coluna é a chave para o `harmonizar_sinan.py` saber de que ano veio cada linha.
- **Consolidação final**: `pd.concat(frames, ignore_index=True, sort=False)`. O `sort=False` é importante porque os schemas variam por ano (2000-2006 tem `con_classi`, 2007+ tem `classi_fin`); sem `sort=False`, o pandas faria union de colunas e poderia reordenar.

**Validações internas**:
- `ftplib.error_perm` é capturado separadamente (arquivo não disponível no FTP para aquele ano)
- `Exception` genérica para outros erros
- `if df is not None and not df.empty` antes de adicionar aos frames
- Relatório final: contagem de arquivos processados, total de registros, colunas, anos presentes

**Bugs históricos**: nenhum documentado. O script é relativamente simples, mas a dependência do PySUS é frágil — o código tem dois fallbacks justamente porque a API mudou.

**Notas de uso**:
- **Este script é o substituto do `baixar_sinan_ftp.py`** que o handoff menciona. O `baixar_sinan_ftp.py` original baixava os `.dbc` mas não os consolidava; o `extract_sinan_dengue.py` faz as duas coisas.
- A versão do PySUS usada na leitura precisa ter `read_dbc` ou `DBC`. Recomendado: `pip install pysus` (versão mais recente) e testar com `script_verificacao.py`.
- Se o PySUS falhar em algum ano, o script imprime `✗` e continua para o próximo. O consolidado final terá só os anos que funcionaram.
- O script **não usa** `ler_dbc_robusto.py` (que é uma alternativa com 3 camadas de fallback). A escolha entre `extract_sinan_dengue.py` e `ler_dbc_robusto.py` depende de qual API do PySUS está disponível no ambiente.
- O `ftp.datasus.gov.br` às vezes fica lento ou indisponível; se o download falhar, rodar de novo (arquivos completos são pulados).

---

### Pipeline SINAN — `ler_dbc_robusto.py`

**Propósito**: Ler os `.dbc` brutos do SINAN Dengue com três estratégias independentes (PySUS legado, pyreaddbc atual, dbc-to-dbf puro Python) e consolidar em um Parquet. Alternativa mais robusta ao `extract_sinan_dengue.py` quando a API do PySUS está quebrada. Foi escrito durante a fase de diagnóstico do problema de leitura dos `.dbc`.

**Entradas**:
- `dados_sinan_dengue_ftp/DENGBR*.dbc` (baixados por `extract_sinan_dengue.py`)
- Sem argumentos.

**Saídas**:
- `dados_sinan_dbf/DENGBR*.dbf` (arquivos convertidos, um por ano)
- `dados_sinan_dengue_ftp/sinan_dengue_2000_2025.parquet` (consolidado; mesmo nome do `extract_sinan_dengue.py`, mas este é o output do `ler_dbc_robusto.py`)

**Dependências**:
- Python: dbfread, pandas
- Opcional: `pysus.utilities.readdbc` (estratégia 1), `pyreaddbc` (estratégia 2), `dbctodbf` (estratégia 3)
- Nenhum outro script.

**Tempo estimado**: 10-20 minutos (a conversão `.dbc` → `.dbf` de 26 arquivos é o passo lento; a leitura em si é rápida).

**Decisões embutidas**:
- **Três estratégias em ordem**: PySUS legado → pyreaddbc atual → dbc-to-dbf puro Python. A primeira que funcionar para cada arquivo é usada. A decisão foi tomada porque cada uma tem dependências diferentes e algumas não estão disponíveis em todos os ambientes.
- **`raw=True` no `dbfread`**: lê os bytes como `bytes`, sem decodificar. Isso evita erros de encoding que o `raw=False` (com `encoding="iso-8859-1"`) pode gerar em campos com caracteres especiais.
- **`ignore_missing_memofile=True`**: alguns `.dbf` do DATASUS têm campos memo ausentes; sem esse flag, o `dbfread` falha.
- **Cache de `.dbf`**: a conversão é feita uma vez; se o `.dbf` já existe, é reutilizado. Isso torna o script re-executável sem reconverter tudo.
- **`ARQUIVO_SAIDA` fora de `DIR_CONVERTIDOS`**: o consolidado vai para `dados_sinan_dengue_ftp/`, no mesmo diretório dos `.dbc`, para ficar junto com a "entrada" do pipeline. Os `.dbf` intermediários ficam em `dados_sinan_dbf/`.

**Validações internas**:
- Verifica se há `.dbc` em `DIR_DADOS` (senão aborta com mensagem)
- Cada estratégia retorna `None` em caso de falha, e o script passa para a próxima
- `if df is not None and not df.empty` antes de adicionar aos frames
- Relatório final: arquivos lidos, arquivos com erro, total de registros, anos presentes

**Bugs históricos**: nenhum documentado. **Foi escrito durante o diagnóstico do problema de leitura dos `.dbc`**, quando o `extract_sinan_dengue.py` falhava em alguns ambientes (PySUS não instalado, ou versão errada).

**Notas de uso**:
- Rodar **depois** de `extract_sinan_dengue.py` (os `.dbc` precisam existir).
- Rodar **antes** de `dbf_para_parquet_streaming.py` (que espera os `.dbf`).
- Se o PySUS está funcionando, o `extract_sinan_dengue.py` já faz o trabalho; o `ler_dbc_robusto.py` é o fallback quando o PySUS falha.
- A conversão `.dbc` → `.dbf` é feita por `pyreaddbc.dbc2dbf` (estratégia 2) ou `dbctodbf.DBCDecompress` (estratégia 3). A estratégia 1 (PySUS legado) lê direto o `.dbc` sem conversão; nesse caso, o `.dbf` não é gerado.
- O script **não pergunta antes de sobrescrever** o consolidado; sobrescreve direto.

---

### Pipeline SINAN — `dbf_para_parquet_streaming.py`

**Propósito**: Converter cada `.dbf` anual do SINAN em um Parquet individual, processando em chunks para controlar a memória. Força **todas** as colunas para string (exceto `ano_arquivo`) para garantir schema consistente entre anos com layouts diferentes. É o que permite o `consolidar_sinan.py` usar `pa.unify_schemas` sem erro de tipo.

**Entradas**:
- `dados_sinan_dbf/DENGBR*.dbf` (26 arquivos, gerados por `ler_dbc_robusto.py` ou pela conversão `.dbc` → `.dbf`)
- Sem argumentos.

**Saídas**:
- `dados_sinan_parquet/sinan_dengue_2000.parquet` a `sinan_dengue_2025.parquet` (26 arquivos)
- Cada Parquet tem todas as colunas como `string` + `ano_arquivo` como `int32`.

**Dependências**:
- Python: dbfread, pandas, pyarrow
- Requer que os `.dbf` existam.

**Tempo estimado**: 10-20 minutos (depende do tamanho dos `.dbf`; o streaming evita OOM, mas a leitura de 26 arquivos grandes é lenta).

**Decisões embutidas**:
- **`CHUNK_SIZE = 50_000`**: cada chunk é um DataFrame de 50k linhas. Esse valor foi escolhido para balancear overhead (chunks pequenos são lentos) e memória (chunks grandes podem causar OOM em máquinas de 8 GB com 26 anos).
- **Todas as colunas como `string`**: `df.fillna("").astype(str)` em uma única operação (não coluna por coluna, para evitar fragmentação). A decisão foi tomada porque os schemas dos `.dbf` variam muito entre anos (tipos mudam, colunas aparecem/desaparecem); forçar tudo para string garante que o `consolidar_sinan.py` consiga unificar os schemas via `pa.unify_schemas`.
- **`ano_arquivo` como `int32`**: única coluna não-string. É derivada do nome do arquivo (`2000 + int(caminho.stem[-2:])`).
- **Pula arquivos já processados**: `if saida.exists(): skip`. Re-executável.
- **Schema fixo via `criar_schema`**: extrai `field_names` do `.dbf` e cria `pa.schema` com todos como `pa.string()`, mais `ano_arquivo` como `pa.int32()`. Esse schema é usado no `pq.ParquetWriter`, garantindo que o Parquet tenha exatamente essas colunas.

**Validações internas**:
- `if saida.exists(): skip` antes de processar
- `try/except` ao redor do processamento; em caso de falha, fecha o writer e continua para o próximo arquivo (não aborta o lote todo)
- Contagem final por arquivo (`✓ N registros salvos`)

**Bugs históricos**: nenhum documentado no script.

**Notas de uso**:
- Rodar **depois** de `ler_dbc_robusto.py` (ou de qualquer conversão `.dbc` → `.dbf`).
- Rodar **antes** de `harmonizar_sinan.py` (que lê os Parquets anuais).
- A decisão de forçar string é **fundamental** para o `consolidar_sinan.py` funcionar sem erro de tipo. Se o `dbf_para_parquet_streaming.py` fosse pulado e os `.dbf` fossem lidos diretamente no `harmonizar_sinan.py`, os tipos seriam inconsistentes entre anos e o `pa.unify_schemas` falharia.
- O script **não pergunta antes de sobrescrever**; arquivos existentes são pulados.
- A memória fica controlada porque `gc.collect()` é chamado após cada chunk. Em máquinas de 4 GB, ainda pode ser apertado; em 8 GB, é tranquilo.

---

### Pipeline SINAN — `harmonizar_sinan.py`

**Propósito**: Harmonizar os microdados SINAN Dengue (2000-2025), mantendo **todas** as colunas originais em lowercase e **adicionando** colunas padronizadas (`cod_mun`, `ano_epi`, `sem_epi`, datas, `sexo`, `raca`, `idade_anos`, `faixa_etaria`, `classificacao_final`, `criterio_confirmacao`, `evolucao_padrao`, `confirmado`, `descartado`, `obito_dengue`, `hospitalizado`, `ano_arquivo`). Processa em chunks via `ParquetFile.iter_batches` para controlar RAM.

**Entradas**:
- `dados_sinan_parquet/sinan_dengue_*.parquet` (26 arquivos, gerados por `dbf_para_parquet_streaming.py`)
- Sem argumentos.

**Saídas**:
- `dados_sinan_harmonizado/sinan_dengue_2000_harm.parquet` a `sinan_dengue_2025_harm.parquet` (26 arquivos)
- Cada arquivo tem as colunas originais (lowercase) + as derivadas.

**Dependências**:
- Python: pandas, numpy, pyarrow
- Requer os Parquets anuais.

**Tempo estimado**: 30-60 minutos (26 arquivos, cada um com ~1M linhas, processados em chunks de 200k).

**Decisões embutidas**:
- **`CHUNK_SIZE = 200_000`**: cada batch é processado independentemente. Esse valor foi escolhido para balancear overhead e memória.
- **`MAPA_SEXO`**: mapeia `M`/`F`/`1`/`2`/`I`/`0`/`9` para `Masculino`/`Feminino`/`Ignorado`. O SINAN usa `1`/`2` (novo) e `M`/`F` (antigo); o mapa cobre ambos.
- **`MAPA_RACA`**: mapeia `1`/`2`/`3`/`4`/`5`/`0`/`9` para `Branca`/`Preta`/`Amarela`/`Parda`/`Indigena`/`Ignorado`. Códigos do IBGE.
- **`para_int32_nullable`**: função crítica que converte séries para `Int32` nullable sem falhar com NaN. Estratégia: preenche NaN temporariamente com 0, faz cast, reaplica máscara. O pandas tem um bug conhecido ao converter `float64` com NaN para `Int32`; essa função contorna.
- **`calcular_idade_anos`**: detecta o schema de idade. Se `nu_idade` existe e `nu_idade_n` não, usa direto. Se `nu_idade_n` existe, decodifica: `unidade = codigo // 1000`, `valor = codigo % 1000`. Unidade 4 = anos; unidade 3 = meses/12; unidades 1-2 = horas/dias → 0 anos.
- **`classificar_faixa_etaria`**: implementação manual (sem `pd.cut`) com 13 faixas etárias compatíveis com o SINAN. Usa `np.select` para performance.
- **`classificar_final`**: **só mapeia códigos 10-13** para "Confirmado" e "5" para "Descartado". **Esta é a limitação**: os códigos 1-4 (usados em 2000-2013) **não** são reconhecidos como "Confirmado". A correção completa está no `reconstruir_sinan_v3.py` (que refaz a classificação por período).
- **`classificar_criterio`**: `1` = Laboratorial, `2` = Clinico-epidemiologico, `3` = Em investigacao, resto = Ignorado. O código `4` (descartado) não é tratado (fica "Ignorado").
- **`classificar_evolucao`**: `1` = Cura, `2` = Obito por dengue, `3` = Obito por outras causas, `4` = Em investigacao.
- **`mapear_serie`**: usa `pd.factorize` + lookup por únicos, em vez de `.map` em cada linha. Isso é ~10x mais rápido em séries grandes.
- **Preservação das colunas originais**: `df.columns = [c.lower() for c in df.columns]` no início, e o DataFrame é retornado com as colunas originais + as derivadas. Isso permite que o `reconstruir_sinan_v3.py` use `con_classi`/`classi_fin` diretamente.
- **`ano_arquivo`**: derivado do nome do arquivo, não do `sem_not`. Isso é importante para a classificação por período (2000-2006 usa `con_classi`; 2007+ usa `classi_fin`).

**Validações internas**:
- `if saida.exists(): skip` antes de processar
- `try/except` ao redor do processamento; em caso de falha, remove o arquivo parcial
- Contagem por arquivo (`✓ N registros, M colunas, K chunks`)

**Bugs históricos**: **O bug mais importante do pipeline SINAN** não está neste script, mas é **causado por ele**: `classificar_final` só reconhece códigos 10-13, mas os anos 2000-2013 usam códigos 1-4. O resultado é que **todos os casos de 2000-2013 eram classificados como "Ignorado"**, e a agregação subsequente perdia ~14 anos de casos confirmados.

**Este bug foi corrigido no `reconstruir_sinan_v3.py`**, que refaz a classificação por período:
- 2000-2006: `con_classi` (1-4 = Confirmado, 5 = Descartado)
- 2007-2013: `classi_fin` (1-4 = Confirmado, 5 = Descartado)
- 2014+: `classi_fin` (10-13 = Confirmado, 5 = Descartado)

O `harmonizar_sinan.py` **não foi corrigido** porque o `reconstruir_sinan_v3.py` consome o microdado harmonizado (que tem `con_classi` e `classi_fin` preservados) e refaz a classificação. A coluna `classificacao_final` do `harmonizar_sinan.py` é **ignorada** pelo `reconstruir_sinan_v3.py` (que usa `classificar_por_periodo` diretamente).

**Notas de uso**:
- Rodar **depois** de `dbf_para_parquet_streaming.py`.
- Rodar **antes** de `consolidar_sinan.py`.
- **Não confiar na coluna `classificacao_final`** produzida por este script para 2000-2013; ela está incorreta (Ignorado). Use o `reconstruir_sinan_v3.py` para a classificação correta.
- A seção `calcular_idade_anos` é a mais delicada; `nu_idade_n` muda de formato entre anos. A implementação cobre os formatos 1-4 (horas, dias, meses, anos).
- O script preserva as colunas originais em lowercase, o que é essencial para o `reconstruir_sinan_v3.py` (que usa `con_classi`, `classi_fin`, `con_evoluc`, `evolucao`, `hospitaliz`, `sexo`, `faixa_etaria`).

---

### Pipeline SINAN — `consolidar_sinan.py`

**Propósito**: Consolidar os 26 Parquets harmonizados em um único arquivo, fazendo unificação **explícita** de schema via `pa.unify_schemas` para não perder colunas que existem em alguns anos e não em outros. É o passo que transforma 26 arquivos em `sinan_dengue_2000_2025_harmonizado.parquet`.

**Entradas**:
- `dados_sinan_harmonizado/sinan_dengue_*_harm.parquet` (26 arquivos)
- Sem argumentos (mas pergunta antes de sobrescrever).

**Saídas**:
- `sinan_dengue_2000_2025_harmonizado.parquet` (consolidado)
- Relatório final em stdout.

**Dependências**:
- Python: pyarrow
- Requer os 26 Parquets harmonizados.

**Tempo estimado**: 10-20 minutos (o `pa.unify_schemas` de 26 schemas é rápido; a escrita do Parquet consolidado é o passo lento).

**Decisões embutidas**:
- **`pa.unify_schemas`**: faz a união de 26 schemas, promovendo tipos quando necessário. Isso é mais robusto do que simplesmente concatenar e deixar o pandas resolver; o pandas pode reordenar colunas ou escolher tipos errados.
- **`ajustar_tabela`**: função que, para cada batch, (a) adiciona colunas ausentes como null, (b) remove colunas extras, (c) reordena para o schema alvo, (d) faz cast final para os tipos do schema unificado. Essa função é o que garante que todos os batches tenham exatamente o mesmo schema do arquivo final.
- **`BATCH_SIZE = 100_000`**: cada batch é escrito independentemente; a memória fica controlada.
- **`pq.ParquetWriter` com schema unificado**: o writer é criado uma vez, no primeiro batch, e reutilizado. Isso garante que o arquivo final tenha o schema exato.
- **Prompt antes de sobrescrever**: `input("Apagar e regenerar? [s/N]: ")`. Se o usuário não digitar `s`, o script aborta.
- **Tratamento de `KeyboardInterrupt`**: fecha o writer, remove o arquivo parcial. Isso evita deixar lixo se o usuário interromper.
- **Tratamento de exceções gerais**: mesma coisa, mais `traceback.print_exc()`.

**Validações internas**:
- Prompt antes de sobrescrever
- `pa.unify_schemas` (se falhar, aborta)
- `pq.read_metadata` ao final, para confirmar row count, colunas, row groups, tamanho
- `KeyboardInterrupt` e `Exception` genérica com cleanup

**Bugs históricos**: nenhum documentado. O script foi escrito depois que o `harmonizar_sinan.py` já estava funcionando, e usa a infraestrutura do PyArrow para evitar os problemas de schema que uma concatenação ingênua teria.

**Notas de uso**:
- Rodar **depois** de `harmonizar_sinan.py`.
- Rodar **antes** de `reconstruir_sinan_v3.py` (que consome o consolidado).
- **Pergunta antes de sobrescrever** o consolidado. Em caso de dúvida, responder `N` e investigar.
- O `pa.unify_schemas` **não promove** tipos incompatíveis (e.g. `string` vs `int32`); se houver conflito, ele usa o tipo "mais amplo" (string). No caso deste pipeline, todas as colunas já são `string` (graças ao `dbf_para_parquet_streaming.py`), exceto `ano_arquivo` (int32). Então a unificação é trivial.
- O script **não valida** o conteúdo (row count esperado, casos, etc.); isso é feito pelo `reconstruir_sinan_v3.py` e pelo `diagnostico_dataset.py`.

---

### Pipeline SINAN — `reconstruir_sinan_v3.py`

**Propósito**: Reconstruir **completamente** o `sinan_semanal_agregado.parquet` a partir do microdado harmonizado, corrigindo os bugs do pipeline anterior: (a) `cod_mun` com 6 dígitos mapeado para 7 via lista oficial do IBGE, (b) `sem_not` em formatos inconsistentes (YYYYWW, WWYYYY, YYWW) detectado e convertido para `(ano_epi, sem_epi)`, (c) classificação de casos refeita por período (1-4 em 2000-2013, 10-13 em 2014+). É o script que produz o `sinan_semanal_agregado.parquet` que alimenta o `merge_final.py`.

**Entradas**:
- `DATASET DENGUE/sinan_dengue_2000_2025_harmonizado.parquet` (consolidado do `consolidar_sinan.py`)
- API do IBGE: `https://servicodados.ibge.gov.br/api/v1/localidades/municipios`
- Sem argumentos.

**Saídas**:
- `sinan_semanal_agregado.parquet` (agregado por `cod_mun × ano_epi × sem_epi`, com `casos_notificados`, `casos_confirmados`, `casos_descartados`, `obitos_dengue`, `obitos_outras`, `hospitalizados`, breakdowns por sexo e faixa etária)
- Relatório final em stdout: shape, municípios, range de anos, totais, confirmados por ano.

**Dependências**:
- Python: pandas, numpy, pyarrow, requests
- Requer o consolidado harmonizado.

**Tempo estimado**: 30-60 minutos (processa ~26M de linhas em chunks de 500k; a classificação por período e a agregação são as etapas lentas).

**Decisões embutidas**:
- **Lista oficial de municípios do IBGE**: baixada via `requests.get` da API `servicodados.ibge.gov.br`. `muns_oficiais = {str(m["id"]).zfill(7) for m in resp.json()}`. Essa lista é a fonte de verdade para validar `cod_mun`.
- **`mapa_6_para_7`**: construído a partir dos códigos de 7 dígitos oficiais, tomando os 6 primeiros. Isso permite mapear códigos de 6 dígitos (que o SINAN usa em alguns anos) para o código de 7 dígitos correto.
- **`corrigir_cod_mun`**: três casos:
  1. Já é 7 dígitos e válido → mantém
  2. É 6 dígitos → mapeia via `mapa_6_para_7`
  3. É 7 dígitos mas inválido → tenta remover zero à esquerda e mapear como 6 dígitos
  O que não se encaixa em nenhum caso vira `NaN` e é filtrado.
- **`corrigir_sem_not`**: detecta o formato pelo comprimento:
  - 6 dígitos: tenta `YYYYWW` (ano em [2000, 2025], semana em [1, 53]); se falhar, tenta `WWYYYY` (semana em [1, 53], ano em [2000, 2025]). **Prioriza `YYYYWW`** quando ambos são válidos (raro).
  - 4 dígitos: `YYWW` (ano = 2000 + YY).
  - Outros: `NaN`.
- **`classificar_por_periodo`**: **a correção mais importante**:
  - 2000-2006: usa `con_classi` (1-4 = Confirmado, 5 = Descartado)
  - 2007-2013: usa `classi_fin` (1-4 = Confirmado, 5 = Descartado)
  - 2014+: usa `classi_fin` (10-13 = Confirmado, 5 = Descartado)
- **`CHUNK = 500_000`**: cada batch é processado independentemente. Valor escolhido para balancear overhead e memória.
- **`observed=True` no `groupby`**: evita criar combinações vazias de categorias (importante para `faixa_etaria` e `sexo`, que são categóricos).
- **Breakdowns de sexo e faixa**: agregações separadas, depois `merge` com a agregação principal.
- **`fillna(0)` + cast para `int32`**: garante que as contagens sejam inteiras e que NaN vire 0 (municípios/semanas sem casos).
- **`anos entre 2000 e 2030`** (implícito no `sem_not`): o `corrigir_sem_not` só aceita anos em [2000, 2025]; o `diagnosticar_e_corrigir_sinan.py` (versão anterior) usava [1999, 2030]. A v3 é mais restritiva.

**Validações internas**:
- Download da lista do IBGE (com `timeout=120`)
- `mask_ok` em `corrigir_cod_mun` e `corrigir_sem_not`: filtra linhas com `cod_mun`, `ano_epi` ou `sem_epi` nulos
- Relatório final: shape, municípios, range de anos, totais, confirmados por ano
- `inv = set(agg["cod_mun"].unique()) - muns_oficiais`: conta municípios inválidos remanescentes (deve ser 0)

**Bugs históricos**: o script **é a correção** de bugs anteriores. O cabeçalho diz "Reconstrução FINAL", e o código corrige explicitamente:
- **`cod_mun` com 6 dígitos**: alguns anos do SINAN usam 6 dígitos; sem correção, esses municípios não casavam com a base (que usa 7). Corrigido via `mapa_6_para_7`.
- **`sem_not` em formatos inconsistentes**: alguns anos usam `YYYYWW`, outros `WWYYYY`, outros `YYWW`. Sem correção, `ano_epi` e `sem_epi` ficavam errados em parte dos anos. Corrigido via `corrigir_sem_not`.
- **Classificação de casos por período**: o `harmonizar_sinan.py` só reconhecia 10-13 como Confirmado, o que zerava os casos de 2000-2013. Corrigido via `classificar_por_periodo`, que usa `con_classi` (2000-2006), `classi_fin` 1-4 (2007-2013) e `classi_fin` 10-13 (2014+).

**As versões anteriores** (`reconstruir_sinan_correto.py`, `diagnosticar_e_corrigir_sinan.py`, `diagnosticar_cod_mun.py`, `diagnosticar_classificacao.py`) foram usadas para diagnosticar e corrigir parcialmente esses bugs. A v3 é a versão consolidada.

**Notas de uso**:
- Rodar **depois** de `consolidar_sinan.py` (o harmonizado precisa existir).
- Rodar **antes** de `merge_final.py` (que consome o agregado).
- A lista do IBGE é baixada a cada execução (não há cache). Se a API do IBGE estiver fora do ar, o script falha; nesse caso, rodar de novo mais tarde.
- O script **não pergunta antes de sobrescrever** o `sinan_semanal_agregado.parquet`; sobrescreve direto.
- A classificação por período **depende** das colunas `con_classi`, `classi_fin`, `ano_arquivo` estarem presentes no harmonizado. Como o `harmonizar_sinan.py` preserva todas as colunas originais em lowercase, isso funciona.
- Os "casos confirmados" do SINAN agora incluem 2000-2013 (antes zerados). O total de 21.587.091 casos da base vem deste script.
- O script não valida contra um total de referência (isso é feito pelo `diagnostico_dataset.py` e pelo `merge_final.py`); apenas agrega e imprime os totais.

