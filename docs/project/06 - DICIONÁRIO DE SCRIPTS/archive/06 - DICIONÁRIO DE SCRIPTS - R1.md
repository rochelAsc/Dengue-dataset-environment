
**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.0
**Data**: 10 de novembro de 2026
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Documento complementar**: `00_ESTADO_ATUAL.md`, `01_MATERIAIS_E_METODOS.md`, `02_DECISOES_E_LIMITACOES.md`, `03_REPRODUTIBILIDADE.md`, `04_DICIONARIO_DE_DADOS.md`

---

## Como usar este documento

Este documento cataloga individualmente cada script do pipeline, com uma ficha técnica de estrutura fixa (propósito, entradas, saídas, dependências, tempo, decisões, validações, bugs, notas). A estrutura idêntica permite comparação direta entre scripts.

O que este documento **não** é:

- **Não é o guia de execução.** A ordem de execução, tempos e troubleshooting estão no `03_REPRODUTIBILIDADE.md`.
- **Não é a justificativa metodológica.** O "porquê" das decisões está no `02_DECISOES_E_LIMITACOES.md`. Aqui registramos "o quê" e "quais decisões o script codifica".
- **Não é análise de resultados.** Os números são citados como referência de validação, não como achados.

Organização:

- **Scripts centrais (Fases 0-3 e pipeline original)**: fichas completas com 10 seções.
- **Scripts auxiliares e diagnósticos não listados no handoff**: fichas completas, ligeiramente mais curtas.
- **Versões anteriores e scripts substituídos**: fichas curtas, apenas para rastreamento histórico.
- **Seções finais**: resumo por fase, scripts não localizados, notas de versão.

Convenções:

- Caminhos absolutos são documentados quando o script depende deles fixamente.
- Exemplos de código são em ASCII (sem acentos dentro de identificadores).
- "Não documentado" aparece quando a resposta não está no código nem nos outros documentos.
- Números exatos prevalecem sobre aproximações quando conhecidos.

---

## Fase 0 — Diagnóstico e auxiliares

### Fase 0 — `diagnostico_dataset.py`

**Propósito**: Diagnóstico completo read-only do dataset. Reporta existência de arquivos, schemas, cobertura por ano, distribuição de nulos em colunas-chave, formato de `cod_mun` por fonte, e sanity checks de PIB, população, clima e ETO. Nunca grava nada em disco.

**Entradas**:
- `BASE = C:\Users\roche\Documents\Datasets do Artigo Dengue`
- Arquivos: `base_analitica_dengue_2000_2025.parquet`, `DATASET SOCIOAMBIENTAL/{pib_municipal_anual,idhm_municipal,gini_municipal,densidade_demografica,municipio_uf_regiao}.parquet`, `DATASET POPULACAO/dados_populacao_parquet/pop_mun_ano.parquet`, `DATASET CLIMA/parquets/dados_clima_semanal.parquet`, `sinan_semanal_agregado.parquet`
- Sem argumentos de linha de comando.

**Saídas**:
- Apenas stdout. Nada gravado em disco.
- Recomendado redirecionar: `python diagnostico_dataset.py *> diag_output.txt` (PowerShell).

**Dependências**:
- Python: duckdb, pyarrow, pandas
- Nenhum outro script do pipeline.

**Tempo estimado**: 1-3 minutos (depende do tamanho do parquet e da velocidade do disco).

**Decisões embutidas**:
- Design report-only: nunca escreve arquivo, nunca altera dados.
- Usa `pyarrow.parquet.read_schema` para listar colunas sem ler dados (leve).
- Sanity regional esperado: CO > SE > S > N > NE.
- Sanity epidemiológico esperado: 2013 ~590/100k, 2015 ~650/100k, 2019 ~628/100k, 2024 ~2.829/100k.
- Sanity populacional: 5.571 municípios devem ter valor de população em todos os anos.

**Validações internas** (14 seções S1-S12):
- S2: existência de cada arquivo
- S3: schema de cada arquivo
- S4: cobertura por `ano_epi` (linhas, muns, semanas, nulos por coluna-chave)
- S5: PIB (cobertura por ano, profundidade por município)
- S6: população (cobertura por ano)
- S7: IDHM/Gini (cobertura por ano)
- S8: qualidade do clima 2024/2025 (detecção de truncamento por semana)
- S9: distribuição semanal do SINAN 2025 (detecção de atraso de notificação)
- S10: cobertura de ETO 2020-2025
- S11: cross-check de municípios entre fontes
- S11b: formato de `cod_mun` por fonte (6 vs 7 dígitos)
- S12: resumo textual de decisões pendentes

**Bugs históricos**: nenhum documentado. Script é diagnóstico puro e nunca foi alterado para corrigir bug.

**Notas de uso**:
- Rodar antes de qualquer fase nova, para calibrar expectativas.
- Em PowerShell, redirecionar com `*>` (captura stdout e stderr). Em bash, `&>` ou `> diag.txt 2>&1`.
- As seções S8, S9, S10 são as mais úteis para detectar truncamento temporal em clima e SINAN.
- Não substitui as validações internas de cada fase; é complementar.

---

### Fase 0 — `inspecionar_brdwgd_zenodo.py`

**Propósito**: Diagnóstico read-only dos seis Parquets do BR-DWGD baixados do Zenodo. Auto-detecta nomes de colunas (não assume schema fixo), verifica cobertura do gap, testa Fernando de Noronha e compara uma semana com a base (NASA POWER). Gera insumo para decidir como fazer o merge da Fase 2.

**Entradas**:
- `BASE_DIR\DATASET CLIMA\brdwgd_zenodo\` com `Tmax_3.2.3.parquet`, `Tmin_3.2.3.parquet`, `pr_3.2.3.parquet`, `RH_3.2.3.parquet`, `Rs_3.2.3.parquet`, `ETo_3.2.3.parquet`
- `base_analitica_dengue_2000_2025.parquet` (opcional; para comparação semanal)
- Sem argumentos de linha de comando.

**Saídas**:
- Apenas stdout. Nada gravado.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: 2-5 minutos (a leitura de Parquets grandes com `read_parquet` é lazy, mas as queries agregadas varrem os arquivos).

**Decisões embutidas**:
- `GAP_START = "2020-08-01"`, `GAP_END = "2024-03-20"` para delimitar o período de sobreposição.
- `COMPARE_WEEK_START = "2023-06-11"`, `COMPARE_WEEK_END = "2023-06-17"`, `COMPARE_ANO = 2023`, `COMPARE_SEM = 24` (uma semana CDC completa) como amostra de comparação.
- `COMPARE_MUNS = [3550308, 1302603, 4314902]` (SP, Manaus, POA) como municípios de referência.
- `VAR_AGG_BASE`: AVG para Tmax/Tmin/RH/Rs, SUM para pr/ETo — confirma que a base tem médias semanais para as variáveis intensivas e somas para as extensivas.
- Auto-detecção via `MUNI_CANDIDATES` e `DATE_CANDIDATES` (não assume `code_muni` nem `date`).

**Validações internas** (11 seções):
- S0: existência dos seis Parquets
- S1: schema de cada Parquet
- S2: auto-detecção de `muni`, `date` e `values`
- S3: amostra de 5 linhas por arquivo
- S4: range de datas
- S5: contagem de municípios e dígitos
- S6: estatísticas por coluna de valor (no gap)
- S7: cobertura do gap (linhas, muns, dias)
- S8: Fernando de Noronha (município 2605459) no gap
- S9: comparação semanal com a base
- S9b: municípios base vs BR-DWGD
- S10: resumo textual com pontos a anotar (schema exato, range, cobertura, comparação)

**Bugs históricos**: nenhum documentado. Foi escrito na Fase 2 inicial para inspecionar os Parquets do Zenodo antes de escrever `fase2_merge_brdwgd.py`.

**Notas de uso**:
- Rodar uma vez, antes de `fase2_merge_brdwgd.py`, para registrar o schema real dos Parquets do Zenodo.
- As seções S6 e S8 são as mais importantes: confirmam a hipótese de que a coluna `value` está em MJ/m²/dia para Rs, mm/dia para pr/ETo, °C para Tmax/Tmin, % para RH.
- A seção S9 é útil como amostra pontual, mas a validação real é feita por `fase2_merge_brdwgd.py`.

---

### Fase 0 — `verificar_names_e_muns.py`

**Propósito**: Lista os valores distintos de `name` em cada Parquet BR-DWGD, compara o conjunto de municípios da base com o do BR-DWGD (detecta ausentes em ambas as direções) e re-compara a semana CDC 24/2023 com filtro `*_mean` para checar unidades. Foi o script que revelou os 6 municípios sem cobertura BR-DWGD e a necessidade de filtrar `name` por estatística.

**Entradas**:
- Os seis Parquets BR-DWGD (mesmo diretório de `inspecionar_brdwgd_zenodo.py`)
- `base_analitica_dengue_2000_2025.parquet`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: 1-3 minutos.

**Decisões embutidas**:
- `AGG = {"pr": "SUM", "ETo": "SUM"}`, resto AVG — reproduz a decisão de agregação final da Fase 2.
- `W_START = "2023-06-11"`, `W_END = "2023-06-17"`, `ANO = 2023`, `SEM = 24` como semana de referência.
- `MUNS = [3550308, 1302603, 4314902]` (SP, Manaus, POA).
- Filtro `*_mean`: escolhe a estatística `mean` de cada Parquet, que é a que corresponde às médias/somas semanais da base (os demais valores do Parquet Zenodo — `max`, `min`, etc. — são estatísticas espaciais e não devem ser usadas).
- Ratio de match: `0.7 <= ratio <= 1.3`.

**Validações internas**:
- S1: DISTINCT `name` por arquivo (mostra a lista completa de estatísticas disponíveis)
- S2: valor de cada estatística para um município-dia
- S3: municípios na base mas ausentes no BR-DWGD (deve revelar 6)
- S3b: municípios no BR-DWGD mas ausentes na base (deve revelar Fernando de Noronha ou outros)
- S4: re-comparação da semana com `name='*_mean'`

**Bugs históricos**: nenhum no próprio script. **O script não corrige, diagnostica.** Suas descobertas foram:
- 6 municípios (1504752, 4212650, 4220000, 4314548, 5006275, 5101837) não têm cobertura no BR-DWGD Zenodo. Solução aplicada: esses municípios ficam com NASA POWER e `eto_source='missing_brdwgd_gap'`.
- O Parquet do Zenodo tem múltiplos `name` por variável (`*_mean`, `*_max`, `*_min`, `*_sum`, `*_count`); usar `*_sum` em vez de `*_mean` para AVG daria valores errados.

**Notas de uso**:
- Rodar antes de `fase2_merge_brdwgd.py` para confirmar os 6 municípios sem BR-DWGD.
- A saída da seção S3 é a lista que aparece em `EXCLUDE_MUNS` no `fase2_merge_brdwgd.py` (que só exclui 4300001/4300002 — municípios extintos — e trata os 6 como `missing_brdwgd_gap`).
- Não confundir "ausente no BR-DWGD" com "ausente no Zenodo": alguns municípios existem no BR-DWGD original, mas o recorte do Zenodo pode não cobri-los.

---

### Fase 0 — `investigar_unknown.py`

**Propósito**: Investigar, na `_v2` (versão com bug), onde estão as 7.083 células com `eto_source='unknown'` e as 378 com `clima_source='nasa_power'` dentro do gap BR-DWGD. Confirma que os "unknown" são justamente os 6 municípios sem cobertura BR-DWGD, e que as células remanescentes de `nasa_power` no gap vêm de semanas com `n_dias_pr < 7` no BR-DWGD (dado parcial).

**Entradas**:
- `base_analitica_dengue_2000_2025_v2.parquet` (versão com bug)
- `brdwgd_semanal_2020_2024.parquet` (intermediário da Fase 2)
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: 1-2 minutos.

**Decisões embutidas**:
- Consulta direta em `_v2` e no intermediário; não altera nada.
- `muns_missing = ['1504752','4212650','4220000','4314548','5006275','5101837']` é a lista de referência dos 6 municípios sem BR-DWGD.
- Filtros de período `(ano_epi > 2020 OR sem_epi >= 32) AND (ano_epi < 2024 OR sem_epi <= 11)` para delimitar o gap.

**Validações internas** (8 seções):
- S1: UNKNOWN por (ano_epi, sem_epi), top 20
- S2: UNKNOWN por UF
- S3: UNKNOWN por cod_mun, top 20
- S4: quantas UNKNOWN cada um dos 6 muns tem
- S5: no gap com `clima_source='nasa_power'`, top 30 (excluindo os 6 muns)
- S6: semanas do gap com `n_dias_pr < 7`
- S7: semanas do BR-DWGD semanal com `pr_sum` ou `eto_sum` NULL
- S8: contagem total de NULL no BR-DWGD semanal

**Bugs históricos**: nenhum no próprio script. **Foi a ferramenta que diagnosticou os bugs da Fase 2 v2.1:**
- Bug: `eto_source='unknown'` era atribuído a células com `eto_sum IS NULL` que não eram `missing_*`. Correção v2.2: separar `missing_2024_2025` de `missing_brdwgd_gap`.
- Bug: `clima_source='nasa_power'` era atribuído a células do gap sem dado BR-DWGD. Correção: manter essas células como `nasa_power` e documentar como gap parcial (não é bug de merge, é gap real do produto).

**Notas de uso**:
- Rodar contra `_v2` **antes** de promover para principal. Depois da correção v2.2, as células `unknown` deixam de existir.
- A saída da seção S5 (com `n_dias_pr < 7`) é o que justifica manter `nasa_power` em algumas células do gap, mesmo com BR-DWGD "disponível" para o município.
- A seção S7 (`pr_sum` NULL no BR-DWGD semanal) deve ser vazia se a Fase 2 estiver correta.

---

### Fase 0 — `investigar_pib_zero.py`

**Propósito**: Investigar as 52 células com `pib_per_capita <= 0` na `_v3` (versão com bug de merge do PIB). Confirma que o bug está no `JOIN` feito com `d.ano_epi` (coluna inexistente no Parquet de PIB 2022-2023), que deveria ser `d.ano`.

**Entradas**:
- `base_analitica_dengue_2000_2025_v3.parquet` (versão com bug)
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: < 1 minuto.

**Decisões embutidas**:
- Filtro `pib_per_capita IS NOT NULL AND pib_per_capita <= 0` para localizar as células afetadas.
- Amostra as células afetadas e mostra `pib_mil_reais` e `pib_source`.
- Verifica se os mesmos municípios têm `pib_mil_reais = 0` em outros anos (para distinguir bug de dado real).

**Validações internas** (3 seções):
- S1: onde estão as 52 células (cod_mun, nome, UF, ano, contagem)
- S2: valores distintos de `pib_mil_reais` nas células afetadas
- S3: os muns afetados têm `pib_mil_reais = 0` em outros anos?

**Bugs históricos**: nenhum no próprio script. **Documentou o bug da Fase 3 v1:**
- Bug: `LEFT JOIN pib_2223 d ON b.cod_mun = d.cod_mun AND b.ano_epi = d.ano_epi` — mas `pib_2223.parquet` tem coluna `ano`, não `ano_epi`. O resultado era `d.pib_mil_reais` sempre NULL, e `COALESCE(d.pib_mil_reais, b.pib_mil_reais)` mantinha o PIB antigo (de SIDRA). Para alguns muns, isso gerava `pib_per_capita` calculado com PIB antigo e população nova, resultando em valores absurdos (inclusive <= 0).
- Correção v2: `b.ano_epi = d.ano` (Fix 1 da fase3_merge_pib.py v2).

**Notas de uso**:
- Rodar contra `_v3` **antes** de promover. Depois do Fix 1, `pib_per_capita <= 0` desaparece.
- A checagem `n_neg == 0` em `fase3_merge_pib.py` (linha final da validação) é a versão "automatizada" desta investigação.

---

### Fase 0 — `verificar_pos_promocao.py`

**Propósito**: Verificar a integridade da base principal após o rename `_v2` → `base_analitica_dengue_2000_2025.parquet`. Checa row count, schema (79 colunas: 75 originais + 4 flags), casos, distribuição de nulos em colunas-chave, sanity epidemiológico, gradiente regional, e integridade do backup `_v1`.

**Entradas**:
- `MAIN = base_analitica_dengue_2000_2025.parquet` (promovida da v2)
- `BACKUP = base_analitica_dengue_2000_2025_v1_backup.parquet`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: 1-2 minutos.

**Decisões embutidas**:
- `expected = 79` e comentário `# 75 originais + 4 flags` — **escrito na era v2 (antes da Fase 3)**. A base atual tem 80 colunas (75 + 4 flags + `pib_source`). Se rodado hoje, imprime AVISO mas não falha. **Divergência documental a anotar:** o script foi escrito antes da Fase 3; sua expectativa de schema está desatualizada.
- 4 flags esperadas: `clima_source`, `eto_source`, `is_transition_week`, `sinan_status`.
- Expectativas de nulos: `null_tmax ~0.5%`, `null_pr ~0.5%`, `null_eto ~7%` (= 529k / 7.6M), `null_pop ~0.2%` (1999-W52 e 2026-W01), `null_pib ~22%` (2000-2001 e 2024-2025), `null_idhm ~0.1%`.
- Verifica que o backup `_v1` **não tem** `clima_source` (é a versão antes das flags).

**Validações internas** (8 seções):
- S1: existência de MAIN e BACKUP (exit 1 se MAIN não existe)
- S2: row count = 7.604.415
- S3: schema (79 colunas, 4 flags, colunas críticas)
- S4: casos = 21.587.091
- S5: sanity epidemiológico (incidência nacional por ano 2013-2025)
- S6: gradiente regional (média 2000-2025)
- S7: distribuição de nulos em 6 colunas-chave
- S8: integridade do backup

**Bugs históricos**: nenhum no próprio script.

**Notas de uso**:
- Rodar **uma vez** após cada promoção (`_v2` → principal, `_v3` → principal, `_v4` → principal).
- Depois da Fase 3, esperar 80 colunas; o script imprimirá AVISO de schema e seguirá (não bloqueia).
- Se quiser atualizar para 80, mudar `expected = 79` para `expected = 80` e adicionar `pib_source` à lista de flags esperadas.
- A seção S8 é útil para confirmar que o backup é o `_v1` original (sem flags).
