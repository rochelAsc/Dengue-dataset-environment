
## Versões anteriores, variantes e diagnósticos avulsos — fichas curtas para rastreamento

As fichas desta seção são reduzidas (propósito, entradas, saídas, dependências, tempo, notas). Não são scripts "de produção" — são versões antigas, variantes descartadas e diagnósticos avulsos. O objetivo é rastrear a evolução do pipeline.

---

### Versão anterior — `agregar_clima_semanal.py` (v1)

**Propósito**: Primeira versão da agregação semanal do clima. Substituída por `agregar_clima_semanal_v2.py` por causa de dois bugs: cálculo CDC baseado em sábado (gerava `sem_epi=0` em datas de transição) e `sum()` sem `min_count=1` (transformava semanas sem dado em `pr_sum=0`).

**Entradas**: `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet` (só BR-DWGD; não unificado com NASA).

**Saídas**: `dados_clima_semanal.parquet` (mesmo nome do v2, sobrescrito).

**Dependências**: pandas, numpy.

**Tempo estimado**: 5-15 minutos.

**Status**: **descartada**. Não rodar; a v2 é a versão ativa.

**Notas**:
- Diferenças em relação à v2: (a) função `cdc_epiweek` usa sábado em vez de quinta; (b) `pr_sum` e `eto_sum` usam `sum()` sem `min_count=1`; (c) não tem `validar_cdc()`; (d) não separa cobertura BR-DWGD vs NASA.
- A v2 mantém o mesmo nome de arquivo de saída, então rodar a v1 sobrescreve o resultado da v2. Não rodar.

---

### Versão anterior — `corrigir_pr_faltante.py` (v1)

**Propósito**: Primeira tentativa de corrigir os municípios com `pr` 100% NaN. Tentava re-extrair do `brclimr` via wrapper Python (que não existe) e, como fallback, imputava pelo código IBGE mais próximo (proxy grosseiro de proximidade geográfica). Também removia linhas NaN antes de imputar, mudando o número de linhas por município.

**Entradas**: `dados_clima_brdwgd_diario.parquet`.

**Saídas**: `dados_clima_brdwgd_diario.parquet` (sobrescrito) e `.parquet.bak2` (backup criado na primeira execução).

**Dependências**: pandas, numpy.

**Tempo estimado**: 5-15 minutos.

**Status**: **descartada**. Substituída por `corrigir_pr_faltante_v2.py` e depois por `corrigir_pr_faltante_v3_geografico.py`.

**Notas**:
- Bugs: (a) tentativa de `from brclimr import fetch_data` (não existe em Python) sempre falhava; (b) imputação por código IBGE mais próximo é proxy ruim; (c) remoção de linhas NaN antes de imputar altera o número de linhas.
- O backup `.bak2` criado por esta versão é a base da v3.

---

### Versão anterior — `corrigir_pr_faltante_v2.py` (v2)

**Propósito**: Segunda tentativa. Imputa pelo código IBGE mais próximo **na mesma UF**, sem remover linhas. Ainda é proxy grosseiro (proximidade de código não é proximidade geográfica).

**Entradas**: `.parquet.bak2` (restaura antes de imputar).

**Saídas**: `dados_clima_brdwgd_diario.parquet` (sobrescrito).

**Dependências**: pandas, numpy.

**Tempo estimado**: 5-15 minutos.

**Status**: **descartada**. Substituída por `corrigir_pr_faltante_v3_geografico.py`.

**Notas**:
- Diferença em relação à v1: filtra por UF, preserva as demais colunas, restaura do `.bak2` antes de imputar.
- Diferença em relação à v3: não usa coordenadas (usa código IBGE); não salva mapa de imputação.

---

### Variante — `reconstruir_sinan_correto.py`

**Propósito**: Variante de `reconstruir_sinan_v3.py` que reconstrói o `sinan_semanal_agregado.parquet` com as correções de `cod_mun` (6→7) e `sem_not` (formatos), mas **não** refaz a classificação por período (usa `classificacao_final` do harmonizado, que tem o bug dos 2000-2013).

**Entradas**: `sinan_dengue_2000_2025_harmonizado.parquet`.

**Saídas**: `sinan_semanal_agregado.parquet`.

**Dependências**: pandas, numpy, pyarrow, requests.

**Tempo estimado**: 30-60 minutos.

**Status**: **substituída por `reconstruir_sinan_v3.py`**. Não rodar.

**Notas**:
- A v3 adiciona `classificar_por_periodo` (usa `con_classi` em 2000-2006, `classi_fin` 1-4 em 2007-2013, `classi_fin` 10-13 em 2014+). Esta variante usa `classificacao_final` do harmonizado, que só reconhece 10-13.
- O nome "correto" é enganoso: corrige `cod_mun` e `sem_not`, mas não a classificação.

---

### Variante — `diagnosticar_e_corrigir_sinan.py`

**Propósito**: Variante que diagnostica o cache do SINAN (range de `ano_epi`/`sem_epi`, valores inválidos) e reconstrói o `sinan_semanal_agregado.parquet` com filtro de validade (`ano_epi` em [1999, 2030], `sem_epi` em [1, 53]). Não refaz a classificação por período.

**Entradas**: `sinan_dengue_2000_2025_harmonizado.parquet` e `sinan_semanal_agregado.parquet` (se existir).

**Saídas**: `sinan_semanal_agregado.parquet` (sobrescrito).

**Dependências**: pandas.

**Tempo estimado**: 30-60 minutos.

**Status**: **substituída por `reconstruir_sinan_v3.py`**.

**Notas**:
- O filtro usa [1999, 2030] e [1, 53]; a v3 usa [2000, 2025] e [1, 53] no `corrigir_sem_not`.
- Não corrige `cod_mun` (6→7) nem `sem_not` (formatos mistos); assume que o harmonizado já está correto.
- Útil apenas como diagnóstico do cache antigo.

---

### Diagnóstico — `diagnosticar_cod_mun.py`

**Propósito**: Diagnóstico dos dois problemas do SINAN: `cod_mun` de 6 dígitos (que não casa com a base de 7) e `sem_not` malformado (que gera `ano_epi`/`sem_epi` inválidos). Mostra a distribuição de tamanhos de `cod_mun` inválido, os códigos inválidos mais frequentes, e investiga se os registros removidos podem ser recuperados.

**Entradas**: `sinan_semanal_agregado.parquet` e `sinan_dengue_2000_2025_harmonizado.parquet`.

**Saídas**: apenas stdout.

**Dependências**: pandas, requests.

**Tempo estimado**: 2-5 minutos.

**Status**: **diagnóstico avulso**, não produz dado de produção.

**Notas**:
- Foi a ferramenta que revelou que os `cod_mun` inválidos eram de 6 dígitos (fáceis de mapear) e que `sem_not` de 4 dígitos era `YYWW` (recuperável).
- As descobertas foram incorporadas em `reconstruir_sinan_v3.py`.

---

### Diagnóstico — `diagnosticar_classificacao.py`

**Propósito**: Investiga quais valores aparecem em `con_classi`/`classi_fin` por período (2000-2006, 2007-2013, 2014+). Foi escrito para confirmar a hipótese de que os códigos 1-4 (usados até 2013) não eram reconhecidos pelo `harmonizar_sinan.py`, que só mapeava 10-13.

**Entradas**: `sinan_dengue_2000_2025_harmonizado.parquet`.

**Saídas**: apenas stdout.

**Dependências**: pandas, pyarrow.

**Tempo estimado**: 2-5 minutos (amostra 500k registros por período).

**Status**: **diagnóstico avulso**.

**Notas**:
- A saída típica confirma: 2000-2006 `con_classi` usa 1-5; 2007-2013 `classi_fin` usa 1-5; 2014+ `classi_fin` usa 10-13 e 5. Isso justifica `classificar_por_periodo` no `reconstruir_sinan_v3.py`.
- O script interrompe a leitura ao acumular 500k registros por período; não lê o arquivo todo.

---

### Variante — `interpolar_atlas.py`

**Propósito**: Interpola IDHM, Gini e renda (`rdpc`) para todos os anos entre 1991 e 2010, com forward-fill para anos > 2010 (mantém o valor de 2010). Foi escrito para uma versão anterior do pipeline, que usava um `atlas_socioeconomico.parquet` (não o `idhm_municipal.parquet` / `gini_municipal.parquet` atuais).

**Entradas**: `DATASET SOCIOAMBIENTAL/atlas_socioeconomico.parquet` (não existe no pipeline atual).

**Saídas**: `DATASET SOCIOAMBIENTAL/atlas_interpolado.parquet` (não usado no pipeline atual).

**Dependências**: pandas, numpy.

**Tempo estimado**: 2-5 minutos.

**Status**: **descartado**. A interpolação é feita dentro do `merge_final.py` (`interpolar_idhm_gini()`), que opera diretamente sobre `idhm_municipal.parquet` e `gini_municipal.parquet`.

**Notas**:
- Diferenças em relação ao `merge_final.py`: este script interpola IDHM, Gini **e** renda (`rdpc`); o `merge_final.py` só interpola IDHM e Gini.
- O `atlas_socioeconomico.parquet` nunca foi gerado no pipeline atual (o `extrair_idhm_odata.py` gera `idhm_municipal.parquet`, não `atlas_socioeconomico.parquet`).

---

### Diagnóstico — `verificar_populacao.py`

**Propósito**: Script de uma linha que imprime a população total do Brasil por ano, somando `populacao_total` de `pop_mun_ano.parquet`. Serve para sanity check (a população de 2024 deve ser ~203 milhões).

**Entradas**: `dados_populacao_parquet/pop_mun_ano.parquet`.

**Saídas**: apenas stdout.

**Dependências**: pandas.

**Tempo estimado**: < 30 segundos.

**Status**: **diagnóstico avulso**.

**Notas**:
- Útil para confirmar que a população está na ordem de grandeza certa antes de rodar `merge_final.py`.
- Não valida por município, só o total nacional.

---

### Diagnóstico — `script_verificacao.py`

**Propósito**: Teste rápido da API do PySUS. Imprime a versão, tenta listar arquivos de dengue 2024 via `pysus.ftp.sinan(...)` e via `pysus.list_files("SINAN")`, com `try/except` para cada. Foi escrito durante o diagnóstico da API do PySUS, que mudou entre versões (a v2 removeu `pysus.ftp.sinan`).

**Entradas**: pacote `pysus`.

**Saídas**: apenas stdout.

**Dependências**: pysus.

**Tempo estimado**: < 1 minuto.

**Status**: **diagnóstico avulso**.

**Notas**:
- Se `pysus.ftp.sinan` não existe na versão instalada, imprime `[ERRO] ...` mas continua.
- Útil para confirmar qual API do PySUS está disponível (a que `extract_sinan_dengue.py` e `ler_dbc_robusto.py` usam).

---

### Diagnóstico — `script_verificacao_dbf.py`

**Propósito**: Verifica a integridade dos arquivos `.dbf` gerados (contagem de registros, número de colunas, amostra das primeiras 5 colunas). Usa streaming do `dbfread` (`load=False`), sem carregar tudo em memória.

**Entradas**: `dados_sinan_dbf/DENGBR*.dbf`.

**Saídas**: apenas stdout.

**Dependências**: dbfread.

**Tempo estimado**: 1-3 minutos (streaming de 26 arquivos).

**Status**: **diagnóstico avulso**.

**Notas**:
- Útil para confirmar que a conversão `.dbc` → `.dbf` funcionou antes de rodar `dbf_para_parquet_streaming.py`.
- Usa `raw=True` (lê bytes, sem decodificar), o que evita erros de encoding.
- O `next(iter(DBF(...)))` para pegar o primeiro registro pode falhar se o `.dbf` está vazio; o `try/except` cobre.

---

### Versão anterior — `testar_unidades.R` (v1)

**Propósito**: Primeira versão do teste de unidades do BR-DWGD via `brclimr`. Testa `statistics = "sum"` para `pr` e `eto` (que é a hipótese **errada**: `sum` retorna soma espacial, não média) e compara com referências INMET para SP, Manaus e POA em janeiro/2020. Foi substituída por `testar_unidades_v2.R`, que testa `statistics = "mean"` e `statistics = "count"`.

**Entradas**: pacote `brclimr`.

**Saídas**: apenas stdout.

**Dependências**: R: `brclimr`, `dplyr`, `tidyr`.

**Tempo estimado**: < 1 minuto.

**Status**: **descartada**. Substituída por `testar_unidades_v2.R`.

**Notas**:
- A v1 usa `statistics = "sum"`; a v2 usa `statistics = "mean"` (correto) e `statistics = "count"` (para confirmar a hipótese de média espacial).
- A v1 não testa `tmax`/`tmin`/`rh`/`rs`; a v2 também não (são médias espaciais sem ambiguidade).
- O bloco de "REFERÊNCIAS" da v1 tem os mesmos valores INMET da v2.

