**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.2 (path formalize + drifts closed)
**Data**: 07 de dezembro de 2026
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Documento complementar**: `00 - ESTADO ATUAL DO DATASET.md`, `01 - MATERIAIS E MÉTODOS.md`, `02 - DECISÕES E LIMITAÇÕES.md`, `03 - REPRODUTIBILIDADE.md`, `04 - DICIONÁRIO DE DADOS.md`, [`05 - DERIVA DOCUMENTAL.md`](05%20-%20DERIVA%20DOCUMENTAL.md), [`07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md`](07%20-%20HISTÓRICO%20E%20CATÁLOGO%20DE%20CÓDIGO.md)
**Índice remissivo**: `06 - DICIONÁRIO DE SCRIPTS/00XX - INDICE REMISSIVO.md`
**Bugs conhecidos**: `06 - DICIONÁRIO DE SCRIPTS/02XX - BUGS CONHECIDOS.md`
**Catálogo / famílias de versão**: [`07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md`](07%20-%20HISTÓRICO%20E%20CATÁLOGO%20DE%20CÓDIGO.md) (Gate A static + Gate B smoke §8; status CANON/SUPERSEDED/…)
**Shards arquivados**: `06 - DICIONÁRIO DE SCRIPTS/archive/` (R1–R9 + `01XX`, supersedidos por este arquivo / pelo 02XX+05)

**Nota de versão 1.2**: D-01…D-09 **closed** em `05`; path formalize (`Path(__file__)`, 0 hardcodes); `extract_sinan_dengue` MISSING / `baixar_sinan_ftp` = entry on-disk; `verificar_pos` expected=80. Ledger: [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] §9.  
**Nota de versão 1.1**: consolidação dos shards R1–R9.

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
- **Versões anteriores e scripts substituídos**: apêndice com fichas curtas (histórico).
- **Seções finais**: resumo por fase, scripts não localizados, ponteiro de derivas → `05 - DERIVA DOCUMENTAL.md`, notas de versão.
- **Navegação alfabética / por status / por fase**: ver `06 - DICIONÁRIO DE SCRIPTS/00XX - INDICE REMISSIVO.md`.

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
- `BASE_DIR = Path(__file__).resolve().parent` (D-09 closed; sem hardcode Documents)
- Arquivos: `base_analitica_dengue_2000_2025.parquet`, `DATASET SOCIOAMBIENTAL/{pib_municipal_anual,idhm_municipal,gini_municipal,densidade_demografica,municipio_uf_regiao}.parquet`, `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano.parquet`, `DATASET CLIMA/parquets/dados_clima_semanal.parquet`, `sinan_semanal_agregado.parquet`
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

**Propósito**: Verificar a integridade da base principal após promoção. Checa row count, schema (**80** colunas, incl. `pib_source`), casos, nulos, sanity epidemiológico, gradiente regional, e integridade do backup `_v1`.

**Entradas**:
- `MAIN = base_analitica_dengue_2000_2025.parquet`
- `BACKUP = base_analitica_dengue_2000_2025_v1_backup.parquet`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: 1-2 minutos.

**Decisões embutidas**:
- `expected = 80` + flags incl. `pib_source` (D-02 **closed**; era 79 pré-Fase 3). Re-run 07/12/2026: schema `[OK] 80`.
- Flags: `clima_source`, `eto_source`, `is_transition_week`, `sinan_status`, `pib_source`.
- Expectativas de nulos: `null_tmax ~0.5%`, `null_pr ~0.5%`, `null_eto ~7%`, `null_pop ~0.2%` (1999-W52 e 2026-W01), `null_pib ~22%` (2000-2001 e 2024-2025), `null_idhm ~0.1%`.
- Verifica que o backup `_v1` **não tem** `clima_source`.

**Validações internas** (8 seções):
- S1: existência de MAIN e BACKUP
- S2: row count = 7.604.415
- S3: schema (80 colunas, 5 flags, colunas críticas)
- S4: casos = 21.587.091
- S5–S8: sanity / gradiente / nulos / backup

**Bugs históricos**: nenhum no próprio script.

**Notas de uso**:
- Rodar após cada promoção (`_v2`/`_v3`/`_v4` → principal).
- Paths via `Path(__file__)` (D-09 closed).


### Fase 0 (extra) — `verificar_fontes_v2.py`

**Propósito**: Diagnóstico read-only das fontes externas usadas para completar o dataset. Verifica, sem baixar dados para o dataset, a cobertura e disponibilidade de: BR-DWGD via `brclimr` (até 2024 ou 2025?), IDHM/Gini municipal via OData do Ipeadata (a série PNAD 2012-2024 tem desagregação municipal?), PIB 2022-2023 no FTP do IBGE (o arquivo existe?) e PIB 2024-2025 (há fonte oficial?). Foi escrito para resolver três dúvidas metodológicas antes de decidir o escopo do dataset.

**Entradas**:
- URLs externas: GitHub/CRAN/r-universe do `brclimr`, OData do Ipeadata, FTP do IBGE (`Pib_Municipios/2022_2023/xlsx/`)
- `Rscript` (opcional; se disponível, testa `brclimr::fetch_data` em 2024-12-31, 2025-01-01, 2024-06-30)
- Sem argumentos de linha de comando.

**Saídas**:
- Apenas stdout. Nenhum arquivo gravado.
- Conclusões textuais explícitas na seção S5 (BR-DWGD, IDHM/Gini, PIB 2022-2023, PIB 2024-2025, População 2024-2025, SINAN 2025).

**Dependências**:
- Python: requests, subprocess, shutil, json, re, platform
- Externas: `Rscript` (opcional; se não estiver no PATH, o teste via `brclimr` é pulado e o script segue para as consultas HTTP)
- Nenhum outro script do pipeline.

**Tempo estimado**: 2-5 minutos (depende do tempo de resposta do Zenodo, Ipeadata e IBGE; cada `HEAD` tem timeout de 20s).

**Decisões embutidas**:
- `TIMEOUT = 20` por requisição; `UA = Mozilla/5.0 (compatible; DenguePipelineDiag/2.0)`.
- Três níveis de teste do BR-DWGD: `Rscript` (teste real), PDF do CRAN/r-universe (leitura de metadados), HTML do GitHub (menções a 2024/2025).
- Três níveis de teste do IDHM/Gini: página da série IPEADATA com `TNIVID=4`, API OData com `NIVELID=4/3/2/1`, e leitura dos anos 2012/2024 no HTML.
- Quatro `HEAD` no FTP do IBGE: o XLSX de 2022-2023, o `indice.txt` do diretório, o diretório em si, e a página HTML do IBGE.
- Conclusão sobre PIB 2024-2025 baseada em nota oficial: "a divulgação do PIB dos Municípios ano de referência 2024 será postergada e realizada em 2027".

**Validações internas** (5 seções):
- S1: BR-DWGD (Rscript/PDF/GitHub)
- S2: IDHM/Gini (Ipeadata, OData, página com `TNIVID=4`)
- S3: PIB 2022-2023 (três `HEAD` no FTP do IBGE)
- S4: PIB 2024-2025 (não há fonte oficial, apenas nota)
- S5: resumo/decisões

**Bugs históricos**: nenhum no próprio script. **Foi o script que documentou que a base do BR-DWGD do `brclimr` vai até 2024 (não 2020-07-31 como o handoff antigo afirmava), e que o IDHM/Gini PNAD 2012-2024 não tem desagregação municipal.**

**Notas de uso**:
- Rodar antes de planejar novas expansões de cobertura temporal (clima, PIB, IDHM).
- A seção S1b (via `Rscript`) é a mais confiável; se `Rscript` não estiver no PATH, o script avisa e segue.
- A seção S2 testa o endpoint OData com `NIVELID=4` explicitamente; se o servidor retornar 200 mas com 0 registros, é sinal de que a série existe mas não tem nível municipal. O script trata isso como "provavelmente não há".
- O script não baixa nada; é seguro rodar em qualquer ambiente com internet.

---

### Fase 0 (extra) — `confirmação_readonly.py`

**Propósito**: Checagem rápida e read-only da base principal após promoção. Confirma 80 colunas, 7.604.415 linhas, 21.587.091 casos e a distribuição de `eto_source`. É uma versão enxuta de `verificar_pos_promocao.py`.

**Entradas**:
- `base_analitica_dengue_2000_2025.parquet`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: duckdb
- Nenhum outro script.

**Tempo estimado**: < 30 segundos.

**Decisões embutidas**:
- `SET threads=4` (paralelismo fixo).
- Esperado: 80 colunas, 7.604.415 linhas, 21.587.091 casos.
- Distribuição de `eto_source` deve bater com a do `fase2b_hargreaves.py`.

**Validações internas**:
- Contagem de colunas
- Contagem de linhas
- Soma de `casos_confirmados`
- Distribuição de `eto_source`

**Bugs históricos**: nenhum.

**Notas de uso**:
- Rodar após cada promoção (pós-Fase 2, pós-Fase 3, pós-Fase 2b) para confirmar que o número mágico não foi corrompido.
- O nome do arquivo tem "confirmação" com "ç" (acento), o que pode causar problemas em terminais com encoding limitado. Em Windows PowerShell, geralmente funciona; em `cmd.exe`, pode falhar. Alternativa: renomear ou chamar via `python -c`.
- Não substitui `verificar_pos_promocao.py`, que é mais completo; é só um "check rápido".

---

### Fase 0 (extra) — `sanity_clima.py`

**Propósito**: Sanity check completo do dataset climático BR-DWGD diário. Investiga `pr=0`, NaN mascarados, padrões regionais, padrões temporais, valida a agregação semanal e checa a distribuição de `pr_sum` no semanal. Foi escrito depois da correção de `corrigir_pr_faltante_v3_geografico.py`, para confirmar que os dados estavam em ordem antes de agregar em semanas CDC.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet`
- `DATASET CLIMA/parquets/dados_clima_semanal.parquet`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: pandas, numpy
- Nenhum outro script.

**Tempo estimado**: 2-5 minutos (lê os dois Parquets completos em memória; o diário do BR-DWGD tem ~45M linhas, o semanal ~7,5M).

**Decisões embutidas**:
- Investigação focada em `pr` (o indicador que historicamente teve problema de imputação e de unidade).
- `pd.set_option("display.width", 220)` e `max_columns=40` para caber no terminal.
- Série temporal de 1100015 (Alta Floresta D'Oeste/RO) como caso de teste conhecido (município que estava 100% NaN em `pr` antes da correção).
- Comparação de janeiro/2000 e janeiro/2024 para os municípios de referência (SP, Manaus, POA).
- Top 20 municípios com menor/maior `pr_sum` semanal média.

**Validações internas** (14 seções):
- S1: carregamento
- S2: investigação direta de 1100015 em jan/2000
- S3: NaN vs zeros em `pr` (nacional)
- S4: NaN por município
- S5: ano por município (1100015)
- S6: comparação entre municípios de Rondônia em jan/2000
- S7: top 20 menores/maiores `pr_sum` semanal média
- S8: distribuição nacional de `pr_sum`
- S9: validação cruzada de temperatura
- S10: padrão sazonal de `pr_sum`
- S11: anomalia de `pr_sum=0` em todas as semanas
- S12: verificação de lags
- S13: conclusão automática (com lista de problemas)
- S14: padrão geográfico por UF

**Bugs históricos**: nenhum no próprio script. **Foi escrito após a correção de `corrigir_pr_faltante_v3_geografico.py`** e documenta o estado "corrigido".

**Notas de uso**:
- Rodar após `corrigir_pr_faltante_v3_geografico.py` e antes de `agregar_clima_semanal_v2.py`.
- A seção S11 é a que confirma se ainda há municípios com `pr_sum=0` em todas as semanas (deve ser 0 após a correção).
- A seção S13 imprime um resumo automático com "problemas detectados"; é útil para decidir se o dado está pronto para agregação.
- Não modifica nada; pode ser rodado quantas vezes quiser.

---

### Fase 0 (extra) — `diagnostico_clima.py`

**Propósito**: Diagnóstico completo do dataset climático BR-DWGD diário, com foco em distribuição de `pr`, padrões geográficos, padrões temporais e validação do cálculo CDC. Foi escrito **antes** de `sanity_clima.py`, na fase de diagnóstico do problema de `pr=0` e do cálculo da semana CDC.

**Entradas**:
- `DATASET CLIMA/parquets/dados_clima_brdwgd_diario.parquet`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: pandas, numpy
- Nenhum outro script.

**Tempo estimado**: 2-5 minutos.

**Decisões embutidas**:
- Foco em `pr` (distribuição, zeros, NaN, padrão mensal, padrão por UF).
- Validação do CDC com 9 datas de referência conhecidas (2000-01-01, 2000-01-02, 2000-01-08, 2000-01-09, 2004-01-01, 2010-01-03, 2014-12-31, 2020-01-05, 2020-12-31).
- Implementação da função `cdc_epiweek` idêntica à de `agregar_clima_semanal_v2.py`, para validar que a agregação vai funcionar.
- Data `2000-01-15` como referência para comparação entre municípios.

**Validações internas** (14 seções):
- S1: carregamento e estrutura
- S2: valores ausentes por coluna
- S3: estatísticas descritivas
- S4: distribuição de `pr`
- S5: proporção de `pr==0` por município
- S6: proporção de `pr==0` por ano
- S7: proporção de `pr==0` por mês
- S8: comparação de municípios-chave (data 2000-01-15)
- S9: série temporal de 1100015 em jan/2000
- S10: série temporal de 3550308 (SP) em jan/2000
- S11: comparação com referências INMET (jan/2000)
- S12: verificação do cálculo CDC
- S13: verificação adicional de `tmax`, `tmin`, `rh`, `eto`, `rs`
- S14: resumo final

**Bugs históricos**: nenhum no próprio script. **Foi escrito durante o diagnóstico do bug de `pr` 100% NaN em alguns municípios** — o script confirma que `1100015` em jan/2000 tem `pr` NaN, `pr=0` ou valores > 0, e compara com municípios da mesma UF.

**Notas de uso**:
- Rodar antes de `sanity_clima.py`, na fase de diagnóstico do problema.
- A seção S11 compara as somas de janeiro/2000 com referências INMET aproximadas (SP ~230 mm, Manaus ~260 mm, POA ~110 mm); valores muito fora indicam problema de unidade ou de imputação.
- A seção S12 confirma que o cálculo CDC está correto para as datas de referência; se falhar, o problema está na implementação, não nos dados.
- Não modifica nada.

---

### Fase 0 (extra) — `inspecionar_populacao.py`

**Propósito**: Inspecionar a estrutura dos DBFs populacionais do DATASUS (POPSVS). Mostra colunas, tipos e primeiras linhas de alguns anos-chave, para confirmar se houve mudança de schema entre 2000 e 2025. Foi escrito antes de `processar_populacao.py` para verificar se um único `processar_ano()` genérico funciona para todos os anos.

**Entradas**:
- `dados_populacao_extraidos/{ano}/*.dbf` para `ANOS_VERIFICAR = [2000, 2007, 2010, 2015, 2020, 2022, 2025]`
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: dbfread, pandas
- Nenhum outro script.

**Tempo estimado**: 1-2 minutos (lê headers e primeiros registros de 7 anos).

**Decisões embutidas**:
- 7 anos de verificação (não os 26): 2000 (início), 2007 (transição de esquema), 2010 (censo), 2015, 2020, 2022, 2025 (fim).
- `DBF(load=False)` para ler apenas o header (rápido).
- Amostra dos 5 primeiros registros de cada ano.
- Contagem total de registros (segunda passada com `load=False`).

**Validações internas**:
- Lista de colunas por ano
- Amostra de 5 registros
- Contagem total de registros

**Bugs históricos**: nenhum.

**Notas de uso**:
- Rodar após `baixar_populacao_ftp.py` (que baixa e extrai os ZIPs) e antes de `processar_populacao.py`.
- Confirma que todos os anos têm as mesmas colunas (`cod_mun`, `ano`, `sexo`, `idade`, `pop`) e que a leitura via `dbfread` funciona em todos.
- A verificação de 2025 é importante porque o POPSVS de 2025 pode ter sido publicado com atraso ou ter schema diferente.

---

### Fase 0 (extra) — `inspecionar_schemas.py`

**Propósito**: Inspecionar os schemas dos 26 Parquets anuais do SINAN e agrupá-los por similaridade. Mostra colunas comuns a todos os anos e colunas exclusivas de cada grupo. Foi escrito antes de `consolidar_sinan.py` para descobrir quais colunas precisariam de unificação de schema.

**Entradas**:
- `dados_sinan_parquet/sinan_dengue_*.parquet` (26 arquivos, um por ano de 2000 a 2025)
- Sem argumentos.

**Saídas**:
- Apenas stdout.

**Dependências**:
- Python: pyarrow
- Nenhum outro script.

**Tempo estimado**: < 1 minuto (lê apenas schemas, sem dados).

**Decisões embutidas**:
- Agrupa anos por `frozenset(schema.names)` — anos com o mesmo conjunto de colunas caem no mesmo grupo.
- Ordena grupos pelo ano mínimo (cronológico).
- Mostra colunas comuns a todos os grupos e exclusivas de cada grupo.

**Validações internas**:
- Contagem total de anos
- Contagem de grupos de schema distintos
- Lista de colunas comuns e exclusivas por grupo

**Bugs históricos**: nenhum.

**Notas de uso**:
- Rodar após `dbf_para_parquet_streaming.py` e antes de `consolidar_sinan.py`.
- A saída típica mostra 2-3 grupos: anos 2000-2006 (schema antigo com `con_classi`, `con_criter`, `con_evoluc`), 2007-2013 (schema intermediário com `classi_fin`, `criterio`, `evolucao`), 2014+ (schema novo). O script confirma isso.
- A lista de colunas comuns é o que `consolidar_sinan.py` usa como base do schema unificado via `pa.unify_schemas`.

---

## Fase 1 — PIB 2022-2023

### Fase 1 — `fase1_pib_2022_2023.py` (v4)

**Propósito**: Baixar, parsear, validar e salvar o PIB municipal 2022-2023 do IBGE. O script descobre o arquivo no FTP do IBGE (priorizando `base_de_dados_2010_2023_xlsx.zip`), extrai do ZIP, detecta o header do Excel, identifica as colunas de código municipal, ano e PIB total, detecta a unidade (milhares/milhões/unidades de reais), valida a soma nacional contra faixas de referência do PIB Brasil, faz validação cruzada com a série antiga (2010-2021) e salva apenas os anos 2022 e 2023 em `pib_2022_2023.parquet`.

**Entradas**:
- FTP do IBGE: `https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/` e `.../xlsx/`
- `DATASET SOCIOAMBIENTAL/pib_municipal_anual.parquet` (série antiga, para validação cruzada)
- Argumentos: `--dry-run` (não grava o parquet final, mas executa todo o pipeline e imprime as validações).

**Saídas**:
- `DATASET SOCIOAMBIENTAL/pib_2022_2023.parquet` (colunas: `cod_mun` (7 dígitos), `ano` (2022 ou 2023), `pib_mil_reais`)
- Logs de descoberta, parse, detecção de unidade, validação cruzada e validação contra referência.

**Dependências**:
- Python: pandas, requests, zipfile, unicodedata, re
- Opcional: `odfpy` (só se precisar ler `.ods`; a ordem de prioridade usa `.xlsx` primeiro)
- Nenhum outro script do pipeline (não depende de `fase0`).

**Tempo estimado**: 2-5 minutos (depende do tempo de download do ZIP do IBGE e do parse do Excel; o arquivo é grande, ~1 MB comprimido, mas o Excel expandido é grande).

**Decisões embutidas**:
- **Prioridade de arquivos**: `base_de_dados_2010_2023_xlsx` (0) > `base_de_dados_2010_2023_ods` (1) > `base_de_dados_2010_2023_txt` (2) > `base_de_dados_2010_2023` genérico (3) > resto (99, ignorado). Essa ordem foi decidida porque o `.xlsx` é o formato mais fácil de parsear e o mais completo.
- **Descarte de "Top 100"**: arquivos com "tabelas_completas" no nome mas sem "base_de_dados" são ignorados. O IBGE publica um `tabelas_completas.xlsx` que é a lista das 100 maiores cidades, não a base completa; o filtro evita confundir.
- **`PIB_BRASIL_REF`**: 2021 (8.400.000.000 a 9.100.000.000 mil reais), 2022 (9.500.000.000 a 10.500.000.000), 2023 (10.500.000.000 a 11.500.000.000). Faixas extraídas de referências públicas do IBGE.
- **Detecção de unidade**: testa fatores `1.0` (milhares), `1e-3` (reais → milhares), `1e3` (milhões → milhares), `1e-6` (unidades → milhares) e escolhe o que faz a soma de 2022 cair na faixa de referência. Se nenhum, avisa e usa 1.0 (assume que já está em milhares).
- **Detecção de colunas**: `find_col` com `requires` e `excludes`. Para `cod_mun`, requer "COD" e "MUNIC", exclui "MESO", "MICRO", "UF", "REGIA", "NOME". Para `pib`, requer "PRODUTO" e "INTERNO" e "BRUTO", exclui "PER", "CAPITA", "VARIA", "PARTICIPA", "RANKING" — isso garante que pegamos o PIB total, não o per capita, não a variação, não a participação.
- **Detecção de header**: percorre as 10 primeiras linhas procurando uma que contenha "MUNIC" ou "COD" e "PIB" ou "PRODUTO". Se não encontrar, tenta a próxima aba. Isso é necessário porque o Excel do IBGE tem múltiplas linhas de cabeçalho (título, subtítulo, fonte, nota).
- **Filtro temporal**: mantém apenas 2022 e 2023 na saída (o script baixa a base 2010-2023 completa, mas só salva os dois anos novos). A base completa é usada para validação cruzada em 2010-2021.
- **Cross-validation**: para 2010-2021, compara a soma do novo arquivo com a soma de `pib_municipal_anual.parquet` (SIDRA) e exige ratio em [0.95, 1.05]; se divergir, avisa.
- **Validação de `cod_mun`**: exige 7 dígitos.

**Validações internas**:
- Descoberta de arquivos: lista os URLs do FTP e a ordem de tentativa
- Parse: mostra abas, linhas de header, colunas detectadas
- `extract_mun_ano_pib`: filtra anos plausíveis (2000-2030), remove duplicatas `(cod_mun, ano)`, valida 7 dígitos
- `detectar_unidade`: confirma que a soma de 2022 cai na faixa de referência
- `validar_contra_existente`: 2010-2021 com ratio em [0.95, 1.05]
- `validar_referencia`: 2022 e 2023 com soma na faixa `PIB_BRASIL_REF`
- Verificação final: contagem de `cod_mun` com 7 dígitos; aviso se algum tiver tamanho diferente

**Bugs históricos**: nenhum documentado no próprio script. **O cabeçalho diz "v4"**, sugerindo que houve 3 versões anteriores. As principais correções ao longo da evolução (inferidas do código):
- v1: baixava o arquivo errado (Top 100) → v2 adicionou o filtro "Top 100"
- v2: não detectava unidade (valores em reais, não em milhares) → v3 adicionou `detectar_unidade`
- v3: falhava no parse do Excel do IBGE (múltiplas linhas de header) → v4 adicionou `_parse_excel_like` com detecção de header
- Outra correção: `find_col` com `excludes` para evitar pegar "PIB per capita" ou "Variação" em vez de "PIB total"

**Notas de uso**:
- Rodar `--dry-run` primeiro para ver as validações sem gravar o parquet.
- O script não pergunta antes de sobrescrever `pib_2022_2023.parquet`; se já existir, sobrescreve direto (mas `--dry-run` evita).
- A seção "Download e parse" pode baixar múltiplos arquivos do FTP (um por candidato) até encontrar um que funcione; isso pode consumir tráfego. Se o `.xlsx` já estiver em cache local, o script ainda baixa de novo (não há cache).
- A detecção de unidade assume que a soma de 2022 cai em [9.5, 10.5] tri. Se o IBGE revisar o PIB de 2022 para fora dessa faixa, a detecção falha e o script usa 1.0 por padrão (assume milhares). Nesse caso, verificar manualmente.
- O script salva `pib_2022_2023.parquet` sem `pib_source` — essa coluna é adicionada pela Fase 3.

---

## Fase 2 — BR-DWGD Zenodo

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
- **2023-W53 / placeholder 2025-W53** (D-07 closed): **não** reivindicar 2025-W53 sob CDC standard. Handoff antigo misturava W53; A-02 / calendário CDC prevalecem.
- **8 muns mudam de fonte**: alguns municípios passam de `nasa_power` (na Fase 2) para `hargreaves_calibrado` (na Fase 2b) se estavam com `missing_2024_2025`. O script não filtra; só aplica. Isso é esperado.
- **1999-W52 com flag errada**: 1999-W52 está fora do período de aplicação, mas o `is_transition_week` da Fase 2 marca como TRUE. Não afeta Hargreaves.
- **Memória de `base_h`**: `base_h` é uma tabela DuckDB intermediária que fica na memória até o `DROP` (que não acontece no script; o `con` é fechado no final, liberando). Em máquinas com 8 GB, pode ser apertado.

**Nota:** observações do handoff; D-07 closed — não reivindicar 2025-W53 CDC.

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


### Pipeline SINAN — `extract_sinan_dengue.py`

> **Status (D-03 closed, 07/12/2026)**: **MISSING** on-disk. Entry executável = `DATASET DENGUE/baixar_sinan_ftp.py`. Ficha abaixo = legado documental apenas — **não rodar** / não citar como passo vivo. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]].

**Propósito**: Baixar os microdados brutos do SINAN Dengue (2000-2025) do FTP do DATASUS em formato `.dbc` e consolidá-los em um único Parquet. É o ponto de entrada do pipeline SINAN *segundo docs legados*; a ficha antiga afirmava que substituía o `baixar_sinan_ftp.py` (então “não localizado”). O download usa `ftplib` puro (sem PySUS no download); a leitura local usa PySUS como primeira opção (com fallback para `pysus.api.extensions.DBC`).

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
- `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano.parquet` (população)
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
- `DATASET POPULAÇÃO/dados_populacao_parquet/pop_mun_ano.parquet` (população)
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


## Resumo por fase

Tabela consolidada com todos os scripts catalogados (fichas completas e curtas), agrupados por fase. Colunas: nome, fase, tempo estimado, `--dry-run` disponível, prompt de confirmação antes de sobrescrever, status (ativa / descartada / diagnóstico).

### Fase 0 — Diagnóstico e auxiliares (handoff)

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `diagnostico_dataset.py` | 0 | 1-3 min | não | não | ativa |
| `inspecionar_brdwgd_zenodo.py` | 0 | 2-5 min | não | não | ativa |
| `verificar_names_e_muns.py` | 0 | 1-3 min | não | não | ativa |
| `investigar_unknown.py` | 0 | 1-2 min | não | não | ativa |
| `investigar_pib_zero.py` | 0 | <1 min | não | não | ativa |
| `verificar_pos_promocao.py` | 0 | 1-2 min | não | não | ativa |

### Fase 0 — Diagnósticos e auxiliares extras (não listados no handoff)

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `verificar_fontes_v2.py` | 0 | 2-5 min | não | não | ativa |
| `confirmação_readonly.py` | 0 | <30s | não | não | ativa |
| `sanity_clima.py` | 0 | 2-5 min | não | não | ativa |
| `diagnostico_clima.py` | 0 | 2-5 min | não | não | ativa |
| `inspecionar_populacao.py` | 0 | 1-2 min | não | não | ativa |
| `inspecionar_schemas.py` | 0 | <1 min | não | não | ativa |

### Fase 1 — PIB 2022-2023

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `fase1_pib_2022_2023.py` (v4) | 1 | 2-5 min | sim | não | ativa |

### Fase 2 — BR-DWGD Zenodo

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `baixar_brdwgd_zenodo.py` (v2) | 2 | 30-90 min | — | não | ativa |
| `fase2_merge_brdwgd.py` (v2.2) | 2 | 5-10 min | sim | sim | ativa |

### Fase 2b — Hargreaves calibrado

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `fase2b_hargreaves.py` (v2) | 2b | 2-3 min | sim | **não** | ativa |

Nota: o handoff afirma que `fase2b_hargreaves.py` tem prompt; o código **não tem**. Divergência documental, ver Notas de versão.

### Fase 3 — Merge do PIB

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `fase3_merge_pib.py` (v2) | 3 | 1-2 min | sim | sim | ativa |

### Pipeline original — SINAN

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `extract_sinan_dengue.py` | SINAN | 30-90 min | não | não | **MISSING** (D-03; ficha legada — não rodar) |
| `ler_dbc_robusto.py` | SINAN | 10-20 min | não | não | ativa (fallback) |
| `dbf_para_parquet_streaming.py` | SINAN | 10-20 min | não | não | ativa |
| `harmonizar_sinan.py` | SINAN | 30-60 min | não | não | ativa (com limitação de classificação) |
| `consolidar_sinan.py` | SINAN | 10-20 min | não | sim | ativa |
| `reconstruir_sinan_v3.py` | SINAN | 30-60 min | não | não | ativa |

### Pipeline original — População e clima (R)

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `baixar_população_ftp.py` | Pop | 5-15 min | não | não | ativa |
| `processar_populacao.py` | Pop | 10-20 min | não | não | ativa |
| `extrair_clima_brdwgd.R` | Clima R | 4-12 h | não | não | ativa |
| `teste_brclimr.R` | Clima R | <1 min | não | não | ativa (diagnóstico) |
| `testar_unidades_v2.R` | Clima R | <1 min | não | não | ativa (diagnóstico) |

### Pipeline original — Clima (Python)

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `baixar_nasa_power.py` | Clima Py | 4-12 h | não | não | ativa |
| `retry_nasa_power.py` | Clima Py | 1-3 h | não | não | ativa |
| `unificar_clima.py` | Clima Py | 5-10 min | não | não | ativa |
| `agregar_clima_semanal_v2.py` | Clima Py | 5-15 min | não | não | ativa |
| `backfill_clima_faltantes.py` | Clima Py | 2-5 min | não | não | ativa |
| `corrigir_pr_faltante_v3_geografico.py` | Clima Py | 5-15 min | não | não | ativa |

### Pipeline original — Socioambiental e merge

| Script | Fase | Tempo | `--dry-run` | Prompt | Status |
|---|---|---|---|---|---|
| `extrair_pib_sidra.py` | Socio | 2-5 min | não | não | ativa |
| `extrair_idhm_odata.py` | Socio | 5-15 min | não | não | ativa |
| `extrair_gini_odata.py` | Socio | 2-5 min | não | não | ativa |
| `densidade_demografica.py` | Socio | 1-3 min | não | não | ativa |
| `uf_regiao_municipios.py` | Socio | <1 min | não | não | ativa |
| `merge_final.py` | Socio | 5-15 min | não | não | ativa |
| `validacao_v3.py` | Socio | 2-5 min | não | não | ativa |

### Versões anteriores, variantes e diagnósticos avulsos (fichas curtas)

| Script | Fase | Tempo | Status | Substituto |
|---|---|---|---|---|
| `agregar_clima_semanal.py` (v1) | Clima Py | 5-15 min | descartada | `agregar_clima_semanal_v2.py` |
| `corrigir_pr_faltante.py` (v1) | Clima Py | 5-15 min | descartada | `corrigir_pr_faltante_v3_geografico.py` |
| `corrigir_pr_faltante_v2.py` (v2) | Clima Py | 5-15 min | descartada | `corrigir_pr_faltante_v3_geografico.py` |
| `reconstruir_sinan_correto.py` | SINAN | 30-60 min | descartada | `reconstruir_sinan_v3.py` |
| `diagnosticar_e_corrigir_sinan.py` | SINAN | 30-60 min | descartada | `reconstruir_sinan_v3.py` |
| `diagnosticar_cod_mun.py` | SINAN | 2-5 min | diagnóstico avulso | — |
| `diagnosticar_classificacao.py` | SINAN | 2-5 min | diagnóstico avulso | — |
| `interpolar_atlas.py` | Socio | 2-5 min | descartado | interpolação no `merge_final.py` |
| `verificar_populacao.py` | Pop | <30s | diagnóstico avulso | — |
| `script_verificacao.py` | SINAN | <1 min | diagnóstico avulso | — |
| `script_verificacao_dbf.py` | SINAN | 1-3 min | diagnóstico avulso | — |
| `testar_unidades.R` (v1) | Clima R | <1 min | descartada | `testar_unidades_v2.R` |

### Totais

- **Fichas completas**: 41 scripts (30 do handoff + 6 extras + 5 R/Python)
- **Fichas curtas**: 12 scripts
- **Total catalogado**: 53 scripts
- **Scripts com `--dry-run`**: 4 (`fase1`, `fase2`, `fase2b`, `fase3`)
- **Scripts com prompt de confirmação**: 3 (`fase2_merge_brdwgd.py`, `fase3_merge_pib.py`, `consolidar_sinan.py`)
- **Scripts de produção** (não diagnóstico, não versão anterior): 31
- **Scripts descartados/substituídos**: 7
- **Scripts de diagnóstico avulso**: 15

---

## Scripts não localizados / presença (D-03 closed)

> **Decisão**: on-disk entry = `baixar_sinan_ftp.py`; `extract_sinan_dengue.py` = **MISSING**. Ledger: [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]].

### `baixar_sinan_ftp.py`

**Status**: **PRESENTE** / passo SINAN on-disk (`DATASET DENGUE/`, mtime `2026-10-14`). Usar este nome em `03` / `00XX`.

### `extract_sinan_dengue.py`

**Status**: **MISSING**. Ficha acima = legado apenas.

**Relacionado**: `ler_dbc_robusto.py` = fallback de leitura DBC.

---


## Apêndice — Versões anteriores / descartados

Fichas curtas para rastreamento histórico (conteúdo do shard R8). Não são scripts de produção — versões antigas, variantes descartadas e diagnósticos avulsos.

---

### Versão anterior — `agregar_clima_semanal.py` (v1)

> **SUPERSEDED** — on-disk: `_superseded/agregar_clima_semanal.py`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (família agregar; R-05).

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

> **SUPERSEDED** — on-disk: `_superseded/corrigir_pr_faltante.py`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (família corrigir_pr).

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

> **SUPERSEDED** — on-disk: `_superseded/corrigir_pr_faltante_v2.py`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (família corrigir_pr).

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

> **SUPERSEDED** — on-disk: `_superseded/reconstruir_sinan_correto.py`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (família SINAN rebuild).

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

> **SUPERSEDED** — on-disk: `_superseded/diagnosticar_e_corrigir_sinan.py`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (família SINAN rebuild).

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

> **SUPERSEDED** — on-disk: `_superseded/interpolar_atlas.py`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (`extrair_atlas.py` MISSING).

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

> **SUPERSEDED** — on-disk: `_superseded/testar_unidades.R`. Ver [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]] (família testar_unidades).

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


---

## Derivas documentadas

Registro canônico: [`05 - DERIVA DOCUMENTAL.md`](05%20-%20DERIVA%20DOCUMENTAL.md) — **D-01…D-09 closed** (07/12/2026). Ledger: [`07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md`](07%20-%20HISTÓRICO%20E%20CATÁLOGO%20DE%20CÓDIGO.md) §9. Bugs/riscos: `02XX - BUGS CONHECIDOS.md`.

**Riscos operacionais identificados** (contexto; não são resoluções de deriva):

- **`merge_final.py` reconstrói o `sinan_semanal_agregado.parquet`** se ele não existir, usando `classificacao_final` do harmonizado (que tem o bug dos 2000-2013). **Sempre rodar `reconstruir_sinan_v3.py` antes e manter o `sinan_semanal_agregado.parquet`**.
- **`backfill_clima_faltantes.py` não é idempotente**: rodar duas vezes duplica as linhas dos 6 municípios. **Não rodar sem restaurar o backup**.
- **`baixar_nasa_power.py` não trata 429**: rodar o `retry_nasa_power.py` depois.
- **`extrair_clima_brdwgd.R`** carrega todos os lotes em memória na consolidação; em máquinas de 4 GB pode falhar.
- **`corrigir_pr_faltante_v3_geografico.py`** depende do backup `.bak2`.
- **`fase1_pib_2022_2023.py`** não tem cache de download.
- **`extrair_idhm_odata.py`** / **`extrair_gini_odata.py`**: IDHM/Gini só 1991/2000/2010; forward-fill em `merge_final.py` para 2011-2025.
- **`processar_populacao.py`**: `groupby.sum()` transforma NaN em 0.

---

## Notas de versão

### Passagem 1.2 (07/12/2026) — drifts closed + path formalize

- D-01…D-09 closed em `05`; `verificar_pos` expected=80; `baixar_sinan_ftp` = entry; path formalize noted; POPULAÇÃO com acento nos paths de ficha onde tocado.
- Evidência: `07` §9 (WIP path + fingerprint merged).

### Passagem Gate B (07/12/2026) — smoke

- `extract_sinan_dengue.py` **MISSING** (D-03). Dry-runs / readonly: `07` §8.

### Passagem Gate A (07/12/2026) — ponteiros ao ledger `07`

- Badges SUPERSEDED / MISSING / D-03 nas fichas e na seção “não localizados” (correção factual de presença; sem reescrita das fichas).
- Cruzamento com [`07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md`](07%20-%20HISTÓRICO%20E%20CATÁLOGO%20DE%20CÓDIGO.md) e `05` (D-01–D-09).

### Versão 1.1 (7 de março de 2026) — consolidação

- Merge dos shards R1–R9 em `docs/06 - DICIONÁRIO DE SCRIPTS.md`.
- Índice remissivo atualizado para apontar ao documento vivo.
- Shards R1–R9 movidos para `06 - DICIONÁRIO DE SCRIPTS/archive/`.
- Derivas abertas apontam para o registro canônico `05 - DERIVA DOCUMENTAL.md` (sem resolução doc↔código neste dicionário).
- Apêndice R8 rotulado como **Versões anteriores / descartados**.

### Versão 1.0 (10 de novembro de 2026)

**Escopo** (origem dos shards):
- Catalogação de 53 scripts: 41 fichas completas + 12 fichas curtas.
- Foco nos 30 scripts do handoff, mais scripts essenciais não listados (diagnósticos, `verificar_fontes_v2.py`, R de teste).
- Fichas curtas para versões anteriores e diagnósticos avulsos.

**Convenções**:
- Nomes de scripts em backticks, exatamente como no disco.
- Caminhos absolutos quando o script depende deles fixamente.
- "Não documentado" quando a resposta não está no código nem nos documentos.
- Números exatos (7.604.415, 21.587.091) quando conhecidos.
- ASCII nos exemplos de código.

---

**Fim do documento 06 — DICIONÁRIO DE SCRIPTS.**

Total catalogado: 53 scripts on-disk (41 fichas completas + 12 fichas curtas) + 2 MISSING citados (`extract_sinan_dengue`, `extrair_atlas`). Derivas D-01…D-09: **closed** — [`05 - DERIVA DOCUMENTAL.md`](05%20-%20DERIVA%20DOCUMENTAL.md). Riscos operacionais identificados: 8.
