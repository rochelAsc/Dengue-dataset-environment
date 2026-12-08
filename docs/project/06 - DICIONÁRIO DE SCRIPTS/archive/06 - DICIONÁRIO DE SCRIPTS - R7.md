
### Pipeline original — `extrair_pib_sidra.py`

**Propósito**: Extrair o PIB municipal da tabela 5938 do SIDRA/IBGE (PIB a preços correntes), para os anos de 2002 a 2021, e salvar em `pib_municipal_anual.parquet`. É a fonte histórica do PIB, complementada pelo `fase1_pib_2022_2023.py` (que cobre 2022-2023) e pelo `fase3_merge_pib.py` (que junta as duas).

**Entradas**:
- API SIDRA/IBGE: `https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/{ano}/variaveis/37?localidades=N6[all]`
- Tabela 5938, variável 37 ("PIB a preços correntes")
- Sem argumentos.

**Saídas**:
- `DATASET SOCIOAMBIENTAL/pib_municipal_anual.parquet` (colunas: `cod_mun`, `nome_municipio`, `ano`, `pib_mil_reais`)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas
- Nenhum outro script.

**Tempo estimado**: 2-5 minutos (20 requisições, uma por ano, com `time.sleep(0.5)` entre elas para respeitar o servidor).

**Decisões embutidas**:
- **Tabela 5938, variável 37**: escolha da tabela que publica o PIB municipal anual a preços correntes. A variável 37 é "PIB a preços correntes" (não per capita, não variação). A variável 513 (PIB per capita) **não é pedida** porque o pipeline recalcula `pib_per_capita` a partir de `pib_mil_reais` e `populacao_total`, garantindo consistência com a população do POPSVS.
- **`ANOS = list(range(2002, 2022))`**: 2002 a 2021. O SIDRA publica a série desde 2002; 2022 e 2023 vêm do `fase1_pib_2022_2023.py` (base mais recente do IBGE, em formato diferente).
- **`localidades=N6[all]`**: N6 = município; `[all]` = todos os municípios.
- **`time.sleep(0.5)`**: entre requisições, para não sobrecarregar o servidor do IBGE.
- **`timeout=120`**: 2 min por requisição (as respostas com 5.571 municípios são grandes).
- **Conversão PT-BR**: `valor.replace(".", "").replace(",", ".")` — o SIDRA retorna valores como `"69.260,391"`, que precisam virar `69260.391`. A conversão é feita por `float(...)` após a substituição.
- **Filtro de valores nulos**: `if valor is not None and valor != "..."`. O SIDRA usa `"..."` para "não disponível"; esses são pulados.
- **`cod_mun` como 7 dígitos**: `str(municipio).zfill(7)`.

**Validações internas**:
- `try/except` por ano; se um ano falha, imprime `✗` e continua
- `if not data or not data[0].get("resultados"): return None` — pula anos vazios
- Relatório final: total de registros, municípios, anos, estatísticas descritivas de `pib_mil_reais`
- `if not todos: print("❌ Nenhum dado baixado."); return` — aborta se tudo falhou

**Bugs históricos**: nenhum documentado. **Escolha de variável**: usar a variável 37 (PIB total) em vez da 513 (PIB per capita) é uma decisão metodológica importante; o `02_DECISOES_E_LIMITACOES.md` deve justificar (consistência com a população do POPSVS).

**Notas de uso**:
- Rodar **antes** de `merge_final.py` (que consome `pib_municipal_anual.parquet`) e **antes** de `fase3_merge_pib.py` (que usa para validação cruzada e para o `pib_source='sidra_5938'`).
- A API do SIDRA pode ficar lenta em horários de pico; o `timeout=120` é generoso, mas se falhar, rodar de novo (não há retomada; anos que falharam ficam de fora).
- O arquivo gerado **cobre 2002-2021**, não 2010-2021 como alguns documentos podem sugerir; a tabela 5938 publica desde 2002.
- Os valores estão em **milhares de reais**, como o nome da coluna indica. A conversão para reais é feita no `merge_final.py` (multiplicando por 1000 para `pib_per_capita`).
- O `nome_municipio` é mantido no Parquet mas **não é usado** pelo `merge_final.py` (que pega o nome da tabela `municipio_uf_regiao.parquet`). É mantido para inspeção manual.

---

### Pipeline original — `extrair_idhm_odata.py`

**Propósito**: Baixar o IDHM municipal via API OData do Ipeadata (série `ADH_IDHM`), com fallback para o XLSX do Atlas do Desenvolvimento Humano (PNUD) caso a API falhe. Salva `idhm_municipal.parquet`.

**Entradas**:
- API OData do Ipeadata: `http://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='ADH_IDHM')`
- Fallback: `http://www.atlasbrasil.org.br/2013/data/rawData/atlas2013_dadosbrutos_pt.xlsx`
- Sem argumentos.

**Saídas**:
- `DATASET SOCIOAMBIENTAL/idhm_municipal.parquet` (colunas: `cod_mun`, `ano`, `idhm`)
- Fallback: `DATASET SOCIOAMBIENTAL/atlas2013_dadosbrutos_pt.xlsx` (arquivo bruto, se o OData falhar)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas, openpyxl (para o fallback XLSX)
- Nenhum outro script.

**Tempo estimado**: 5-15 minutos (a API OData pagina; o XLSX do Atlas tem ~200 MB).

**Decisões embutidas**:
- **Tentativa 1: API OData**. É a via preferencial porque retorna dados já estruturados. O Ipeadata pagina com `@odata.nextLink`; o script itera até o fim.
- **Tentativa 2: XLSX do Atlas**. Fallback se o OData falhar (rede, mudança de API). Baixa o arquivo bruto do Atlas 2013 e processa a aba `MUN 91-00-10`, que tem IDHM para 1991, 2000 e 2010 por município.
- **Filtro por nível municipal**: `df = df[df["nivel"].str.upper().str.contains("MUNIC", na=False)]`. O OData retorna dados para Brasil, regiões, UFs e municípios; o filtro mantém só municípios.
- **`cod_mun` como 7 dígitos**: `str.replace(r"\D", "", regex=True).str.zfill(7)`. O OData pode retornar o código com formatação (pontos, traços); a regex remove tudo que não é dígito.
- **`ano` extraído de `VALDATA`**: `pd.to_datetime(df["data"], errors="coerce").dt.year`. O OData retorna `VALDATA` como datetime.
- **`drop_duplicates(["cod_mun", "ano"])`**: o OData pode ter duplicatas (e.g. revisões); o script mantém a primeira.
- **Fallback `processar_xlsx`**: identifica a coluna de código municipal (`CODMUN` ou `CÓD`) e as colunas de IDHM por ano (`IDHM 1991`, `IDHM 2000`, `IDHM 2010`, ou variantes). Derrete para formato longo.
- **`DIR_DADOS.mkdir(parents=True, exist_ok=True)`**: cria o diretório se não existir.
- **`HEADERS` com User-Agent de navegador**: alguns servidores do Ipeadata/Atlas bloqueiam requests sem UA.

**Validações internas**:
- `baixar_via_odata`: `if "TERCODIGO" not in df.columns: print("⚠ TERCODIGO não encontrado na resposta."); return None` — aborta se a API mudou
- Filtro municipal: conta quantos registros sobraram (`print(f"Filtrado para municípios: {len(df):,} (de {antes:,})")`)
- `dropna(subset=["cod_mun", "ano", "idhm"])` — remove linhas incompletas
- `df[df["cod_mun"].str.len() == 7]` — só 7 dígitos
- `baixar_xlsx_atlas`: `if arq.exists(): print("✓ já existe"); return arq` — cache do XLSX
- `processar_xlsx`: `if col_cod is None: print("⚠ Coluna de código não encontrada"); return None` — aborta se o layout do XLSX mudou
- Relatório final: shape, municípios, anos, min/max de IDHM

**Bugs históricos**: nenhum documentado no script. **Bug histórico do pipeline**: o `verificar_fontes_v2.py` documentou que a série PNAD 2012-2024 do Ipeadata **não tem desagregação municipal** (só regiões e UFs). O IDHM municipal existe apenas para 1991, 2000 e 2010 (Censo). Para 2011-2025, o `merge_final.py` faz forward-fill do valor de 2010, e o `02_DECISOES_E_LIMITACOES.md` documenta como limitação.

**Notas de uso**:
- Rodar **antes** de `merge_final.py`.
- A API OData do Ipeadata é instável; se falhar, o fallback XLSX do Atlas é acionado automaticamente. O XLSX é grande (~200 MB) e a leitura via `openpyxl` é lenta (~2-5 min), mas é confiável.
- **O IDHM só tem 1991, 2000 e 2010**. Para 2011-2025, o `merge_final.py` interpola/forward-fill. A limitação deve estar no `02_DECISOES_E_LIMITACOES.md`.
- O script **não pergunta antes de sobrescrever** o `idhm_municipal.parquet`; sobrescreve direto.
- O `atlas2013_dadosbrutos_pt.xlsx` fica no diretório de dados se o fallback for acionado; pode ser deletado depois de gerar o Parquet.
- O `extrair_gini_odata.py` é o análogo para Gini; os dois scripts têm estrutura semelhante, mas o do Gini busca a série no catálogo primeiro (porque o código pode variar).

---

### Pipeline original — `extrair_gini_odata.py`

**Propósito**: Baixar o Gini municipal via API OData do Ipeadata. Diferente do IDHM (que tem `SERCODIGO` fixo), o Gini é buscado no catálogo de metadados primeiro, porque o código exato pode variar (`ADH_GINI`, `ADH_GINI_G`, etc.). Salva `gini_municipal.parquet`.

**Entradas**:
- API OData do Ipeadata: `http://www.ipeadata.gov.br/api/odata4/Metadados` (catálogo) e `ValoresSerie(SERCODIGO='...')` (valores)
- Sem argumentos.

**Saídas**:
- `DATASET SOCIOAMBIENTAL/gini_municipal.parquet` (colunas: `cod_mun`, `ano`, `gini`)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas
- Nenhum outro script.

**Tempo estimado**: 2-5 minutos.

**Decisões embutidas**:
- **Busca no catálogo**: `encontrar_serie_gini()` consulta `/Metadados` e filtra por `"GINI" in cod or "GINI" in nome` e `"ADH" in cod or "MUNIC" in nome`. Isso porque o `SERCODIGO` do Gini não é tão estável quanto o do IDHM.
- **Prioridade**: se encontrar `ADH_GINI` ou `ADH_GINI_G`, usa; senão, usa a primeira candidata. A prioridade evita pegar séries específicas (e.g. Gini por sexo ou por raça).
- **Mesma estrutura do IDHM**: filtro municipal, `cod_mun` 7 dígitos, `ano` de `VALDATA`, `drop_duplicates`, `dropna`.
- **Sem fallback XLSX**: o Gini não é extraído do Atlas neste script; se a API falhar, o script aborta. O `02_DECISOES_E_LIMITACOES.md` deve registrar essa dependência.
- **`HEADERS` com User-Agent de navegador**: mesmo motivo do IDHM.

**Validações internas**:
- `if serid is None: print("❌ Nenhuma série de Gini encontrada."); return` — aborta se o catálogo não tem série
- `if not todos: return None` — aborta se a série está vazia
- Filtro municipal (mesma lógica do IDHM)
- Relatório final: shape, municípios, anos, min/max/mediana de Gini

**Bugs históricos**: nenhum documentado. **Bug histórico do pipeline**: como o IDHM, o Gini municipal só está disponível para 1991, 2000 e 2010 (Censo). Para 2011-2025, o `merge_final.py` faz forward-fill. A limitação está no `02_DECISOES_E_LIMITACOES.md`.

**Notas de uso**:
- Rodar **antes** de `merge_final.py`.
- A busca no catálogo é robusta a mudanças de `SERCODIGO`, mas **não** a mudanças de estrutura da API (se o endpoint `/Metadados` mudar, o script falha).
- O script imprime as séries candidatas (`print(f"  {c['SERCODIGO']} — {c['SERNOME']}")`); é útil para confirmar qual foi escolhida.
- **O Gini só tem 1991, 2000 e 2010**. A limitação é a mesma do IDHM.
- O script **não pergunta antes de sobrescrever**; sobrescreve direto.
- O script **não tenta o fallback XLSX**; se a API do Ipeadata estiver fora do ar, não há Gini municipal. O `02_DECISOES_E_LIMITACOES.md` deve documentar essa fragilidade.

---

### Pipeline original — `densidade_demografica.py`

**Propósito**: Calcular a densidade demográfica municipal (hab/km²) combinando a área territorial (tabela 1301 do SIDRA/IBGE, para 2010) com a população anual do POPSVS. Salva `densidade_demografica.parquet` (colunas: `cod_mun`, `ano`, `area_km2`, `densidade_hab_km2`).

**Entradas**:
- SIDRA/IBGE: `https://apisidra.ibge.gov.br/values/t/1301/n6/all/v/615/p/2010` (área territorial)
- `DATASET POPULACAO/dados_populacao_parquet/pop_mun_ano.parquet` (população)
- Sem argumentos.

**Saídas**:
- `DATASET SOCIOAMBIENTAL/densidade_demografica.parquet` (colunas: `cod_mun`, `ano`, `area_km2`, `densidade_hab_km2`)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas
- Requer o `pop_mun_ano.parquet`.

**Tempo estimado**: 1-3 minutos.

**Decisões embutidas**:
- **Tabela 1301, variável 615, período 2010**: a área territorial é **fixa** (não muda anualmente, exceto por desmembramentos, que são raros). A escolha de 2010 (último censo com áreas oficiais publicadas na tabela 1301) é uma decisão metodológica: para anos posteriores, a área é a mesma; para anos anteriores, também (com raras exceções).
- **`limpar_numero`**: função que trata formatos PT-BR (`69.260,391` → `69260.391`), `-`, `..`, `X`, `NA` → `None`.
- **`cod_mun` como 7 dígitos**: `str.zfill(7)`.
- **`densidade_hab_km2 = populacao_total / area_km2`**: cálculo direto, por `cod_mun` e `ano`.
- **Diagnóstico com municípios conhecidos**: `3550308` (São Paulo, ~1521 km²), `1500602` (Altamira, ~159533 km²), `1100015` (Alta Floresta D'Oeste, ~7067 km²), `3304557` (Rio de Janeiro, ~1200 km²). O script compara o valor obtido com o esperado e imprime `✓` ou `⚠`. Isso foi útil para detectar problemas de unidade.
- **Sem prompt**: sobrescreve direto.

**Validações internas**:
- `limpar_numero` retorna `None` para valores inválidos; `dropna(subset=["area_km2"])` remove
- Diagnóstico com 4 municípios conhecidos (ratio 0.95-1.05 = `✓`)
- Relatório final: shape, municípios, min/mediana/max de área e densidade

**Bugs históricos**: nenhum documentado. **O diagnóstico com municípios conhecidos foi adicionado após um bug de unidade** (o SIDRA retornava a área em km², mas o script original podia tratar como m²; o ratio próximo de 1 confirmou que estava correto).

**Notas de uso**:
- Rodar **antes** de `merge_final.py`.
- A área é **fixa em 2010**; para anos anteriores a 2010, a área é a mesma (com raras exceções de desmembramentos, que não são tratadas). Documentar no `02_DECISOES_E_LIMITACOES.md`.
- O diagnóstico com municípios conhecidos é útil; se algum der `⚠`, investigar antes de usar.
- O script **não pergunta antes de sobrescrever**; sobrescreve direto.
- **Não confundir** densidade demográfica (hab/km²) com densidade de casos; o segundo é calculado no `merge_final.py` como `incidencia_100k` (casos por 100k hab).

---

### Pipeline original — `uf_regiao_municipios.py`

**Propósito**: Baixar a estrutura territorial do IBGE (municípios, UFs, regiões, mesorregiões, microrregiões) e salvar em `municipio_uf_regiao.parquet`, para o `merge_final.py` enriquecer a base com `uf_sigla`, `regiao_sigla`, `nome_mesorregiao`, etc.

**Entradas**:
- API do IBGE: `https://servicodados.ibge.gov.br/api/v1/localidades/municipios`
- Sem argumentos.

**Saídas**:
- `DATASET SOCIOAMBIENTAL/municipio_uf_regiao.parquet` (colunas: `cod_mun`, `nome_municipio`, `cod_uf`, `uf_sigla`, `uf_nome`, `cod_regiao`, `regiao_sigla`, `regiao_nome`, `cod_mesorregiao`, `nome_mesorregiao`, `cod_microrregiao`, `nome_microrregiao`)
- Relatório final em stdout.

**Dependências**:
- Python: requests, pandas
- Nenhum outro script.

**Tempo estimado**: < 1 minuto.

**Decisões embutidas**:
- **Navegação aninhada**: a API retorna `m["microrregiao"]["mesorregiao"]["UF"]["regiao"]`. O script extrai todos os níveis em um loop, com `try/except` por município.
- **`cod_mun` como 7 dígitos**: `str(m["id"]).zfill(7)`.
- **`cod_uf` como 2 dígitos**: `str(uf.get("id", "")).zfill(2)`.
- **`cod_regiao`**: o IBGE usa 1 dígito (1=Norte, 2=Nordeste, 3=Sudeste, 4=Sul, 5=Centro-Oeste). O script mantém como string, sem zfill.
- **`try/except` por município**: alguns municípios podem ter estrutura incompleta (e.g. sem mesorregião); o script imprime `⚠` e continua.
- **Ordenação por `cod_mun`**: `df.sort_values("cod_mun").reset_index(drop=True)`.

**Validações internas**:
- `resp.raise_for_status()` — aborta se a API falhar
- `try/except (KeyError, TypeError)` por município
- Relatório final: shape, UFs, regiões, municípios sem UF, distribuição por região
- Amostra de 5 municípios

**Bugs históricos**: nenhum documentado.

**Notas de uso**:
- Rodar **antes** de `merge_final.py`.
- A API do IBGE é estável; se falhar, rodar de novo (não há retomada, mas o script é rápido).
- A estrutura de mesorregião/microrregião do IBGE foi **substituída** por "regiões intermediárias" e "regiões imediatas" em 2017; este script usa a estrutura antiga, que ainda é a que o IBGE publica na API de localidades. Documentar no `02_DECISOES_E_LIMITACOES.md` se relevante.
- O script **não pergunta antes de sobrescrever**; sobrescreve direto.

---

### Pipeline original — `merge_final.py`

**Propósito**: Construir a base analítica final (`base_analitica_dengue_2000_2025.parquet`) juntando SINAN (casos), clima (BR-DWGD + NASA POWER), população (POPSVS), PIB (SIDRA), IDHM/Gini (Ipea) e densidade demográfica, em uma grade município × semana CDC. Calcula `incidencia_100k` e `pib_per_capita`, e faz interpolação/forward-fill do IDHM/Gini para 2000-2025.

**Entradas**:
- `sinan_semanal_agregado.parquet` (casos)
- `DATASET CLIMA/parquets/dados_clima_semanal.parquet` (clima)
- `DATASET POPULACAO/dados_populacao_parquet/pop_mun_ano.parquet` (população)
- `DATASET SOCIOAMBIENTAL/pib_municipal_anual.parquet` (PIB histórico, SIDRA 2002-2021)
- `DATASET SOCIOAMBIENTAL/idhm_municipal.parquet`, `gini_municipal.parquet`
- `DATASET SOCIOAMBIENTAL/densidade_demografica.parquet`
- `DATASET SOCIOAMBIENTAL/municipio_uf_regiao.parquet`
- Sem argumentos.

**Saídas**:
- `base_analitica_dengue_2000_2025.parquet` (75 colunas, 7.604.415 linhas; depois das fases 2/3/2b, vira 80)
- Relatório final em stdout.

**Dependências**:
- Python: pandas, numpy
- Requer todos os Parquets de entrada (validados em `validar_paths()`).

**Tempo estimado**: 5-15 minutos (o merge de 5.571 × 1.365 = 7,6M linhas é o passo lento; a interpolação de IDHM/Gini é rápida).

**Decisões embutidas**:
- **Grade município × semana**: `construir_grade()` faz produto cartesiano de `muns` (de `pop_mun_ano.parquet`) com `chaves` (união de `(ano_epi, sem_epi)` do clima e do SINAN). Isso gera 5.571 × 1.365 = 7.604.415 linhas, que é o tamanho final.
- **`validar_paths()`**: verifica existência de 8 arquivos; aborta se algum faltar.
- **`agregar_sinan()`**: reutiliza `sinan_semanal_agregado.parquet` se já existe; senão, **reconstrói a partir do harmonizado** com a mesma lógica do `reconstruir_sinan_v3.py`. **Isso é um risco**: se o `sinan_semanal_agregado.parquet` for deletado, o `merge_final.py` tenta reconstruir com `classificacao_final` (que tem o bug dos 2000-2013), e o total de casos fica errado. **Sempre manter o `sinan_semanal_agregado.parquet`**.
- **`interpolar_idhm_gini()`**: cria grade `muns × anos(2000-2025)`, merge com IDHM/Gini (que só têm 1991, 2000, 2010), interpola linearmente com `limit_direction="both"`, e faz `ffill().bfill()`. Para 2011-2025, mantém o valor de 2010. Documentar no `02_DECISOES_E_LIMITACOES.md`.
- **`LEFT JOIN` para cada bloco**: SINAN, clima, população, PIB, IDHM/Gini, densidade, UF/região. Todos por `cod_mun` (+ `ano_epi`/`sem_epi` quando aplicável).
- **`incidencia_100k = casos_confirmados / populacao_total * 100000`**: calculado com `np.where(pop_mask, ..., np.nan)`, onde `pop_mask = populacao_total > 0`. Se população é 0 ou NaN, `incidencia_100k` é NaN (não 0, não divisão por zero).
- **`pib_per_capita = (pib_mil_reais * 1000) / populacao_total`**: mesma lógica; se população é 0/NaN, NaN.
- **`casos_*` como `int32`**: `fillna(0)` + `astype("int32")` — semanas sem notificação ficam com 0, não NaN. Isso é metodologicamente importante: "não notificado" é diferente de "notificação ausente".
- **`sort_values(["cod_mun", "ano_epi", "sem_epi"])`**: ordena a base final; os lags são recalculados nas fases 2/2b, mas a ordem inicial é importante para o `LAG` funcionar.
- **Sem prompt**: sobrescreve `base_analitica_dengue_2000_2025.parquet` direto.

**Validações internas**:
- `validar_paths()`: 8 arquivos obrigatórios
- `agregar_sinan`: `if ARQ_SINAN_SEMANAL.exists(): reutiliza` (não reconstrói)
- Relatório final: shape, municípios, anos, semanas, registros com casos > 0, total de casos
- **Completude por bloco**: `%` de preenchimento de cada grupo de colunas (SINAN, clima tmax, chuva, população, PIB, IDHM, Gini, densidade, UF). Útil para detectar problemas.
- **Não** valida 7.604.415/21.587.091 (isso é feito pelo `verificar_pos_promocao.py` e pelo `diagnostico_dataset.py`); se os totais estiverem errados, o problema é upstream.

**Bugs históricos**: nenhum documentado no script. **Riscos históricos**:
- **Bug de `classificacao_final` em 2000-2013**: se o `sinan_semanal_agregado.parquet` for reconstruído pelo `merge_final.py` (sem o `reconstruir_sinan_v3.py`), os casos de 2000-2013 são zerados. **Sempre rodar `reconstruir_sinan_v3.py` antes**.
- **Bug de `populacao_total` em 1999-W52 e 2026-W01**: a população não existe para 1999 e 2026 (POPSVS cobre 2000-2025). O `merge_final.py` deixa `populacao_total` NaN nessas semanas, e `incidencia_100k` NaN. Isso é esperado e documentado no `verificar_pos_promocao.py` (`null_pop ~0.2%`).
- **Interpolação de IDHM/Gini**: o forward-fill para 2011-2025 mantém o valor de 2010; isso pode subestimar a melhoria socioeconômica real. Documentar no `02_DECISOES_E_LIMITACOES.md`.

**Notas de uso**:
- **Ordem de execução**: `reconstruir_sinan_v3.py` → `extrair_clima_brdwgd.R` → `baixar_nasa_power.py` → `retry_nasa_power.py` → `unificar_clima.py` → `backfill_clima_faltantes.py` → `corrigir_pr_faltante_v3_geografico.py` → `agregar_clima_semanal_v2.py` → `processar_populacao.py` → `extrair_pib_sidra.py` → `extrair_idhm_odata.py` → `extrair_gini_odata.py` → `densidade_demografica.py` → `uf_regiao_municipios.py` → `merge_final.py`.
- O script **não pergunta antes de sobrescrever**; sobrescreve direto. Fazer backup antes de re-rodar.
- O `agregar_sinan()` reutiliza o `sinan_semanal_agregado.parquet`; **não deletar** esse arquivo, senão a reconstrução interna pode reproduzir o bug de classificação.
- A `interpolar_idhm_gini()` usa `interpolate(method="linear", limit_direction="both")` seguido de `ffill().bfill()`. Isso preenche 1991-2000, 2000-2010 e 2010-2025. Para 2025, o valor é o de 2010.
- O relatório de completude é a ferramenta mais útil para detectar problemas; `populacao_total` deve ser ~99.8%, `pib_mil_reais` ~78% (2000-2001 e 2024-2025 são NULL), `idhm`/`gini` ~99.9%.
- O script **não** cria as colunas `clima_source`, `eto_source`, `is_transition_week`, `sinan_status` — essas são adicionadas pela Fase 2 (`fase2_merge_brdwgd.py`). O `merge_final.py` gera a base "pré-fases", com 75 colunas.

---

### Pipeline original — `validacao_v3.py`

**Propósito**: Validação epidemiológica e climática da base final (ou de uma versão dela): incidência por região (com deduplicação de população), correlação clima × casos (pooled e nacional), e sazonalidade por região. Foi escrito durante a fase de validação da v3, mas continua útil para validações posteriores.

**Entradas**:
- `base_analitica_dengue_2000_2025.parquet` (ou uma versão `_v3`; o caminho é hardcoded)
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: pandas, numpy
- Nenhum outro script.

**Tempo estimado**: 2-5 minutos.

**Decisões embutidas**:
- **`COLS`**: 17 colunas (casos, população, UF, região, Tmax/Tmed/pr, e lags de Tmax/pr). O script carrega só essas, para economizar memória.
- **`pop_f` e `casos_i`**: cast defensivo para `float64`/`int64`. `populacao_total` pode ser `Int32` nullable; o cast para `float64` com `fillna(0)` evita problemas no `groupby`.
- **`regiao_sigla` e `uf_sigla`**: `astype("string").fillna("IGNORADO")` — o `IGNORADO` aparece para 1999-W52 e 2026-W01 (municípios sem UF/região). O script exclui `IGNORADO` da análise regional.
- **Incidência por região (S1)**: **deduplica população** por `(cod_mun, ano_epi)` — sem isso, a população seria somada 52 vezes por ano, inflando o denominador e subestimando a incidência. A correção foi feita na v3 (daí o nome).
- **Média por região (S1)**: filtra 1999 e `IGNORADO`; `groupby("regiao_sigla")["inc_100k"].agg(["mean", "max"])`.
- **Incidência em anos-chave (S1)**: 2013, 2015, 2019, 2023, 2024.
- **Correlação clima × casos (S2)**: filtra 2010-2020 (período com BR-DWGD original, sem imputação de `pr`), municípios com ≥ 10 casos no período. Correlação **pooled** (todas as observações) e **nacional** (agregação por semana).
- **Sazonalidade (S3)**: pico semanal por região (2010-2024), top 5 semanas.
- **Sem prompt**: só lê, não grava.

**Validações internas**:
- `print(f"Total de linhas: {len(df):,}")` — confirma 7.604.415
- `print(f"Região IGNORADO: ...")` — quantas linhas sem região
- S1: incidência por região (média, max), anos-chave
- S2: correlação pooled e nacional
- S3: pico semanal por região

**Bugs históricos**: **a v3 corrige um bug da v1/v2**: a incidência por região era calculada somando a população **sem deduplicar** por `(cod_mun, ano_epi)`, inflando o denominador e subestimando a incidência em ~52x. A v3 corrige com `pop_dedup = df[...].drop_duplicates(["cod_mun", "ano_epi"])`. O nome "validacao_v3" refere-se à **v3 da base**, não à v3 do script; mas o script também foi corrigido na mesma época.

**Notas de uso**:
- Rodar **depois** de `merge_final.py` e, idealmente, **depois** de `fase2_merge_brdwgd.py` (para ter o clima do Zenodo) e **depois** de `fase2b_hargreaves.py` (para ter ETo completo).
- As correlações são **descritivas**, não causais; o script não faz inferência estatística (sem p-valor, sem intervalo de confiança). Para o artigo, usar métodos apropriados.
- A seção S2 filtra 2010-2020 para evitar o período de imputação; para o período completo (2000-2025), a correlação seria diferente (mas o script não faz).
- O script **não pergunta nada**; só lê e imprime.
- O `ARQ` é hardcoded para a base principal (não `_v3`); se quiser validar uma versão específica, mudar o caminho.

