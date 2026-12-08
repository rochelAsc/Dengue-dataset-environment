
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
