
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
| `extract_sinan_dengue.py` | SINAN | 30-90 min | não | não | ativa (substitui `baixar_sinan_ftp.py`) |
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

## Scripts não localizados

### `baixar_sinan_ftp.py`

**Status**: **não localizado no disco**.

**Substituto**: `extract_sinan_dengue.py` (ver ficha na seção "Pipeline original — SINAN").

**Justificativa**:
- O `extract_sinan_dengue.py` faz exatamente o que o nome do script original sugere: baixa `DENGBR*.dbc` do FTP do DATASUS e consolida em Parquet. A diferença é que o `extract_sinan_dengue.py` também faz a leitura via PySUS, enquanto o `baixar_sinan_ftp.py` provavelmente só baixava (a leitura seria feita por outro script).
- O `ler_dbc_robusto.py` é o fallback quando o PySUS falha; ele também consome os `.dbc` baixados pelo `extract_sinan_dengue.py`.
- O handoff já previa essa possibilidade ("se algum script não existir no disco, documentar como não localizado e indicar o substituto").

**Nota**: se o `baixar_sinan_ftp.py` for encontrado em outro diretório, ele deve ser adicionado a este documento na seção "Pipeline original — SINAN", com ficha completa.

---

## Notas de versão

### Versão 1.0 (10 de novembro de 2026)

**Escopo**:
- Catalogação de 53 scripts: 41 fichas completas + 12 fichas curtas.
- Foco nos 30 scripts do handoff, mais 11 scripts essenciais não listados (diagnósticos, `verificar_fontes_v2.py`, R de teste).
- Fichas curtas para versões anteriores e diagnósticos avulsos, para rastreamento histórico.

**Divergências documentais identificadas** (o código é a fonte de verdade):

1. **`fase2b_hargreaves.py`**: o handoff afirma que o script tem prompt de confirmação antes de sobrescrever `_v4.parquet`; o código **não tem** esse prompt. O script sobrescreve direto.

2. **`verificar_pos_promocao.py`**: o script espera 79 colunas (`expected = 79`, comentário "75 originais + 4 flags"), mas a base atual tem 80 colunas (pós-Fase 3, com `pib_source`). O script foi escrito antes da Fase 3; imprimirá AVISO de schema, mas não bloqueia. **Se quiser atualizar**, mudar `expected = 80` e adicionar `pib_source` à lista de flags esperadas.

3. **`fase2_merge_brdwgd.py`**: o handoff menciona "8 bugs corrigidos"; o cabeçalho do código documenta explicitamente **2** (v2.2). Os outros 6 devem estar no `02_DECISOES_E_LIMITACOES.md` seção 8. A lista completa precisa ser conferida no documento 02 antes de ser citada como fato.

4. **`fase2b_hargreaves.py` (observações não-críticas)**: o handoff menciona "2023-W53/2025-W53" como observação; 2025 não tem W53 no calendário CDC. A observação pode estar desatualizada ou se referir a 2020-W53 (coberto pelo BR-DWGD, não pelo Hargreaves). Verificar no `02_DECISOES_E_LIMITACOES.md`.

5. **`extrair_pib_sidra.py`**: o script cobre 2002-2021, não 2010-2021 como alguns documentos podem sugerir. A tabela 5938 do SIDRA publica desde 2002.

6. **`baixar_sinan_ftp.py`**: não localizado. Substituto: `extract_sinan_dengue.py`.

7. **`fase2b_hargreaves.py`**: o script **não pergunta** antes de sobrescrever; o handoff afirma que pergunta. Se for desejável ter prompt, adicionar `input("Sobrescrever? [s/N]:")` antes do `COPY`.

**Riscos identificados** (para documentar no `02_DECISOES_E_LIMITACOES.md`, se ainda não estiver):

- **`merge_final.py` reconstrói o `sinan_semanal_agregado.parquet`** se ele não existir, usando `classificacao_final` do harmonizado (que tem o bug dos 2000-2013). **Sempre rodar `reconstruir_sinan_v3.py` antes e manter o `sinan_semanal_agregado.parquet`**.

- **`backfill_clima_faltantes.py` não é idempotente**: rodar duas vezes duplica as linhas dos 6 municípios. **Não rodar sem restaurar o backup**.

- **`baixar_nasa_power.py` não trata 429**: rodar o `retry_nasa_power.py` depois, para cobrir os municípios que falharam.

- **`extrair_clima_brdwgd.R`** carrega todos os lotes em memória na consolidação (`map_dfr`); em máquinas de 4 GB, pode falhar. Alternativa: usar `arrow::open_dataset` + `write_parquet` streaming (modificação necessária).

- **`corrigir_pr_faltante_v3_geografico.py`** depende do backup `.bak2`; se não existir, rodar `corrigir_pr_faltante.py` (v1) uma vez para criá-lo, ou copiar manualmente o `.parquet` para `.parquet.bak2`.

- **`fase1_pib_2022_2023.py`** não tem cache: rebaixa o ZIP do IBGE a cada execução. Se o arquivo for grande, considerar adicionar cache local.

- **`extrair_idhm_odata.py`** e **`extrair_gini_odata.py`** só têm IDHM/Gini para 1991, 2000 e 2010 (Censo). Para 2011-2025, o `merge_final.py` faz forward-fill. Documentar como limitação.

- **`processar_populacao.py`** faz `groupby.sum()` que transforma NaN em 0; municípios sem população em um ano ficam com `populacao_total = 0` (não NaN). O `merge_final.py` usa `populacao_total > 0` para calcular incidência, então isso é tratado, mas a semântica é "população ausente = 0" e não "população desconhecida = NaN".

**Convenções deste documento**:
- Nomes de scripts em backticks, exatamente como no disco.
- Caminhos absolutos quando o script depende deles fixamente.
- "Não documentado" quando a resposta não está no código nem nos documentos.
- Números exatos (7.604.415, 21.587.091, R² = 0,80) quando conhecidos.
- ASCII nos exemplos de código.

**Agradecimentos**: este documento foi escrito com base no código dos 53 scripts, nos documentos `00` a `04`, e no handoff do documento 06. Divergências entre o código e os documentos foram anotadas ao longo do texto; o código é a fonte de verdade.

---

**Fim do documento 06 — DICIONÁRIO DE SCRIPTS.**

Total de rodadas: 9. Total de scripts catalogados: 53 (41 fichas completas + 12 fichas curtas). Divergências documentais identificadas: 7. Riscos operacionais identificados: 7.
