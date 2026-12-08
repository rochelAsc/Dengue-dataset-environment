**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.3
**Data**: 07 de dezembro de 2026
**Status**: vivo. Última revisão: 07/12/2026 (adjudicação D-01–D-09; path formalize + fingerprint).
**Propósito**: registro central de **deriva documental** — discordâncias doc↔código ou doc↔doc. Entradas abertas aguardam passe código+histórico; entradas **closed** trazem decisão + evidência. Bugs de comportamento: [[06 - DICIONÁRIO DE SCRIPTS/02XX - BUGS CONHECIDOS]]. Ledger: [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]].

---

## Como usar / quando fechar

1. **Abrir**: discordância clara entre documentos, documento↔código, ou handoff↔árvore → nova entrada `D-NN` com status `open`.
2. **Não fechar** por preferência editorial sem evidência.
3. **Fechar** após passe conjunto **código + histórico** (ou fingerprint/smoke on-disk). Status → `closed` com decisão + critério.
4. Bugs de pipeline ficam em `02XX`. Itens `D-*` do antigo §7 de `02XX` moram **aqui**.

---

## Entradas

### D-01 — Prompt de confirmação em `fase2b_hargreaves.py`

| Campo | Conteúdo |
|---|---|
| **ID** | D-01 |
| **Tópico** | Prompt antes de sobrescrever `_v4.parquet` |
| **Claim A** | Handoff / Notas de versão do dicionário afirmam que o script pergunta antes de sobrescrever. | **Fonte A**: handoff; R9 “Notas de versão”; antigo §7 de `02XX` |
| **Claim B** | O código **não** tem `input()` / prompt; sobrescreve direto (há `--dry-run`). | **Fonte B**: `fase2b_hargreaves.py`; R9 tabela Fase 2b (Prompt = **não**); R-07 em `02XX` |
| **Status** | **closed** |
| **Decisão** | Claim B vence. Código tem `--dry-run` e **não** tem `input()`. A afirmação de prompt no handoff/docs estava **errada**. Um prompt futuro seria feature nova, não verdade atual. |
| **Evidência** | Gate A static; Gate B dry-run sem prompt; WIP path formalize re-smoke. |

---

### D-02 — `verificar_pos_promocao.py`: 79 vs 80 colunas

| Campo | Conteúdo |
|---|---|
| **ID** | D-02 |
| **Tópico** | Schema esperado pós-promoção |
| **Claim A** | Script / fichas: `expected = 79` (“75 originais + 4 flags”). | **Fonte A**: `verificar_pos_promocao.py` (pré-fix); fichas R1/R9 |
| **Claim B** | Docs da base viva (00–04) e estado pós-Fase 3: **80** colunas (inclui `pib_source`). | **Fonte B**: `00`; `04`; base de referência em `02XX` |
| **Status** | **closed** |
| **Decisão** | Claim B / docs vivos. Checker atualizado: `expected = 80` + `pib_source` na lista de flags. |
| **Evidência** | Re-run pós-fix: exit 0; schema `[OK] 80`; 5 flags `[OK]` (`_wip_path_formalize`). |

---

### D-03 — Download SINAN: `baixar_sinan_ftp.py` vs `extract_sinan_dengue.py`

| Campo | Conteúdo |
|---|---|
| **ID** | D-03 |
| **Tópico** | Primeiro script do pipeline SINAN (nome canônico vs disco) |
| **Claim A** | Docs listam `baixar_sinan_ftp.py` e/ou tratam `extract_sinan_dengue.py` como substituto ativo. | **Fonte A**: `01` §10.1; `03` §4.1; `00XX`; ficha `06` |
| **Claim B (legado)** | Afirmava: `baixar_sinan_ftp.py` não localizado; `extract_*` faz download. | **Fonte B**: R9; ficha `06` legada |
| **Status** | **closed** |
| **Decisão** | On-disk entry = `DATASET DENGUE/baixar_sinan_ftp.py` (**PRESENTE**). `extract_sinan_dengue.py` = **MISSING**. Docs de repro devem usar `baixar_sinan_ftp` como passo executável; ficha de `extract_*` permanece só como legado. |
| **Evidência** | Gate A static; inventário em `07`. |

---

### D-04 — `fase2_merge_brdwgd.py`: “8 bugs” vs “2” (cabeçalho)

| Campo | Conteúdo |
|---|---|
| **ID** | D-04 |
| **Tópico** | Contagem de bugs corrigidos na Fase 2 |
| **Claim A** | Handoff: script teve **8** bugs corrigidos. | **Fonte A**: handoff; R3/R9; `01XX` §5.1 |
| **Claim B** | Cabeçalho v2.2 documenta explicitamente **2** late fixes. Catálogo `02XX` lista **8** IDs `BUG-F2-001`…`008`. | **Fonte B**: cabeçalho `fase2_merge_brdwgd.py`; `02XX` §3 |
| **Status** | **closed** (both-true) |
| **Decisão** | **Ambos verdadeiros em registros distintos**: `02XX` cataloga 8 `BUG-F2-*` na evolução da fase; o header v2.2 documenta 2 correções tardias explícitas. Citar ambos sem “8 vs 2” como contradição. |
| **Evidência** | Side-by-side header ↔ `02XX`. |

---

### D-05 — PIB SIDRA: cobertura 2002–2021 vs wording 2010–2021

| Campo | Conteúdo |
|---|---|
| **ID** | D-05 |
| **Tópico** | Janela temporal da série SIDRA 5938 / validação cruzada |
| **Claim A** | Script e vários docs: série SIDRA / `pib_municipal_anual` cobre **2002–2021**. | **Fonte A**: `extrair_pib_sidra.py`; `00`; `01`; `04` |
| **Claim B** | Outros trechos usam **2010–2021** (validação cruzada FTP×SIDRA). | **Fonte B**: R9 nota 5; `01` tabela “Razão vs SIDRA 2010–2021”; `02` anos sobrepostos |
| **Status** | **closed** (both-true) |
| **Decisão** | Cobertura da série SIDRA = **2002–2021**. **2010–2021** = janela de validação cruzada (overlap FTP×SIDRA) apenas — não a cobertura da série. |
| **Evidência** | Script SIDRA + wording de cross-val em `fase1` / `01` / `02`. |

---

### D-06 — Árvore de paths: `_docs` / `_historico` vs layout atual do repo

| Campo | Conteúdo |
|---|---|
| **ID** | D-06 |
| **Tópico** | Caminhos e nomes da documentação / histórico |
| **Claim A** | Docs legados descrevem raiz standalone com `_docs\` / `_historico\` e nomes `00_ESTADO_ATUAL.md`. | **Fonte A**: `03` (pré-sync) |
| **Claim B** | Layout vivo: `Artigos Dengue/docs/` (00–07) e `Artigos Dengue/historico/`; dados em `Datasets do Artigo Dengue/`. | **Fonte B**: árvore do workspace |
| **Status** | **closed** |
| **Decisão** | Claim B. Layout canônico = `Artigos Dengue/docs` + `historico`. Wording `_docs`/`_historico` é archive-only. |
| **Evidência** | Árvore do clone; `03` §3 já alinhado ao layout vivo. |

---

### D-07 — Observação handoff 2023-W53 / 2025-W53 no Hargreaves

| Campo | Conteúdo |
|---|---|
| **ID** | D-07 |
| **Tópico** | Semanas 53 citadas nas observações não-críticas da Fase 2b |
| **Claim A** | Handoff lista observação envolvendo **2023-W53/2025-W53**. | **Fonte A**: handoff; R9 nota 4; `01XX` §4.1 |
| **Claim B** | Calendário CDC / A-02: 2025 **não** tem W53 no CDC standard. | **Fonte B**: R9; `02XX` A-02; `02` limitações |
| **Status** | **closed** |
| **Decisão** | Não reivindicar **2025-W53** como semana CDC standard válida. Manter notas de **2023-W53** / células `missing_*` / transição conforme A-02 e docs `00`/`02`/`04` (células placeholder na base ≠ existência no calendário). |
| **Evidência** | `02XX` A-02; fingerprint `eto_source` `missing_2024_2025` / `missing_brdwgd_gap` = 5.571 cada. |

---

### D-08 — Pós-Fase 2: 79 colunas nos backups vs base viva 80

| Campo | Conteúdo |
|---|---|
| **ID** | D-08 |
| **Tópico** | Contagem de colunas em artefatos intermediários vs base promovida |
| **Claim A** | Fichas / repro: `_v2` / backups `_v2`/`_v3` com **79** cols. | **Fonte A**: `03` árvore (pré-fingerprint); R1/R3 |
| **Claim B** | Base viva: **80** cols após Fase 3 (`pib_source`). | **Fonte B**: `00`; `04` |
| **Status** | **closed** |
| **Decisão** | Timeline on-disk (fingerprint 07/12/2026): **v1=75**, **v2=79**, **v3=80** (não 79), **principal=80**. Mesmos `nrows` (7.604.415) e `SUM(casos_confirmados)` (21.587.091). `v3` e principal têm o mesmo ncols mas **col_hash distinto** (schemas/ordem diferentes; principal pós-Hargreaves). Docs que diziam v3=79 estavam errados. |
| **Evidência** | `_wip_fingerprint.md` → merged em `07` §9 / `00` §2.2. |

---

### D-09 — Paths absolutos legados nos scripts (38/53) — leftover pós-move

| Campo | Conteúdo |
|---|---|
| **ID** | D-09 |
| **Tópico** | Hardcode `C:\Users\roche\Documents\Datasets do Artigo Dengue` após relocação |
| **Claim A** | Layout vivo sob o clone Github; path antigo standalone removido no move. | **Fonte A**: árvore; README; `07` |
| **Claim B** | **38/53** scripts hardcodavam o path pré-move (Gate A/B). | **Fonte B**: Gate A; Gate B (junction necessário) |
| **Status** | **closed** |
| **Decisão** | Path formalize concluído: `Path(__file__)`-relative roots em 38 scripts; **0** hardcodes absolutos restantes; dry-runs / readonly passam **sem junction**. Junction **não** é política. |
| **Evidência** | `_wip_path_formalize.md` → merged em `07` §9. |

---

## Índice rápido

| ID | Tópico | Status |
|---|---|---|
| D-01 | Prompt `fase2b_hargreaves` | **closed** |
| D-02 | `verificar_pos_promocao` 79 vs 80 cols | **closed** |
| D-03 | Download SINAN: `baixar_*` presente / `extract_*` ausente | **closed** |
| D-04 | Fase 2 “8” vs “2” bugs | **closed** (both-true) |
| D-05 | PIB SIDRA 2002–2021 vs 2010–2021 | **closed** (both-true) |
| D-06 | Paths `_docs`/`_historico` vs árvore atual | **closed** |
| D-07 | W53 handoff vs calendário CDC | **closed** |
| D-08 | Backup cols (v1=75 / v2=79 / v3=**80** / principal=80) | **closed** |
| D-09 | Paths absolutos legados no código | **closed** |

**Leftover open:** nenhum.

---

## Notas de versão

| Versão | Data | Mudanças |
|---|---|---|
| 1.3 | 07/12/2026 | Adjudicação: D-01…D-09 **closed** (incl. both-true D-04/D-05). Fingerprint: v3=80 ≠ principal por col_hash. Path formalize: 0 hardcodes; smoke sem junction. |
| 1.2 | 07/12/2026 | Gate B: D-09 = leftover pós-move + smoke/junction; D-02 nota live 79 vs 80; status open. |
| 1.1 | 07/12/2026 | D-03: nota factual Gate A; novo D-09. Ponteiro ao doc `07`. |
| 1.0 | 07/12/2026 | Criação. Migração dos D-* do antigo §7 de `02XX`. |
