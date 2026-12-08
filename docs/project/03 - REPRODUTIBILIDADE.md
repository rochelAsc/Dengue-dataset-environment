
**Projeto**: Dengue Brasil 2000-2025
**Versão deste documento**: 1.1
**Data**: 07 de dezembro de 2026
**Base de referência**: `base_analitica_dengue_2000_2025.parquet` (80 colunas, 7.604.415 linhas)
**Documento complementar**: [[00 - ESTADO ATUAL DO DATASET]], [[01 - MATERIAIS E MÉTODOS]], [[02 - DECISÕES E LIMITAÇÕES]], [[04 - DICIONÁRIO DE DADOS]], [[05 - DERIVA DOCUMENTAL]], [[07 - HISTÓRICO E CATÁLOGO DE CÓDIGO]]
**Env Python**: `requirements.txt` na raiz do repo (duckdb 1.5.6, pandas 2.3.3, pyarrow 25.0.0; Python 3.14.x)

---

## 1. Como usar este documento

Este documento é o guia operacional para reproduzir o pipeline do zero em uma máquina nova, ou para retomar o trabalho após um intervalo. Foi escrito para ser escaneável, não para ser lido linearmente.

O documento cobre:
- Pré-requisitos de software e hardware
- Estrutura de pastas
- Ordem de execução dos scripts
- Tempos estimados
- Como validar o resultado
- Como restaurar de um backup
- Troubleshooting de erros conhecidos

Convenções:
- Comandos em `PowerShell` para Windows (ambiente em que o pipeline foi executado)
- Caminhos relativos à raiz do repositório
- Números exatos quando conhecidos (evita ambiguidade)

---

## 2. Pré-requisitos

### 2.1 Software

| Software | Versão mínima | Versão testada | Observação |
|---|---|---|---|
| Python | 3.10 | 3.14.6 | Ver `requirements.txt` na raiz |
| R | 4.2 | 4.6.1 | Necessário para `brclimr` (R **não** smoked no Gate B) |
| DuckDB | 0.10 | 1.5.6 | Pin em `requirements.txt` |
| PyArrow | 14.0 | 25.0.0 | Pin em `requirements.txt` |
| pandas | 2.0 | 2.3.3 | Pin em `requirements.txt` |
| NumPy | 1.24 | (instalado com pandas) | Para Hargreaves |
| requests | 2.28 | (instalado com Python) | Para download HTTP |

### 2.2 Pacotes R

| Pacote | Versão | Instalação |
|---|---|---|
| `brclimr` | 0.2.0 | `install.packages('brclimr', repos='https://cloud.r-project.org')` |
| `arrow` | (dependência) | `install.packages('arrow')` |
| `dplyr` | (dependência) | `install.packages('dplyr')` |
| `terra` | (dependência) | `install.packages('terra')` |

### 2.3 Hardware

| Recurso | Mínimo | Recomendado | Observação |
|---|---|---|---|
| RAM | 8 GB | 16 GB | DuckDB usa até 8 GB por padrão |
| Disco livre | 30 GB | 50 GB | Base + backups + intermediários + fontes |
| Internet | Banda larga | Banda larga | Downloads totalizam ~25 GB |

### 2.4 Verificação do ambiente

Antes de começar, rodar:

```powershell
python --version
& "C:\Program Files\R\R-4.6.1\bin\Rscript.exe" -e "cat(R.version.string, '\n')"
python -c "import duckdb, pyarrow, pandas, numpy; print('OK')"
```

Se todos os comandos retornarem sem erro, o ambiente está pronto.

---

## 3. Estrutura de pastas

### 3.1 Estrutura completa

```
Dengue-dataset-environment/                          (raiz do repositório)
├── README.md
├── Artigos Dengue/
│   ├── docs/
│   │   ├── 00 - ESTADO ATUAL DO DATASET.md
│   │   ├── 01 - MATERIAIS E MÉTODOS.md
│   │   ├── 02 - DECISÕES E LIMITAÇÕES.md
│   │   ├── 03 - REPRODUTIBILIDADE.md
│   │   ├── 04 - DICIONÁRIO DE DADOS.md
│   │   ├── 05 - DERIVA DOCUMENTAL.md
│   │   ├── 06 - DICIONÁRIO DE SCRIPTS.md (+ pasta 00XX/02XX)
│   │   └── 07 - HISTÓRICO E CATÁLOGO DE CÓDIGO.md
│   ├── historico/
│   │   ├── HANDOFF 1 — Projeto Dengue Brasil 2000–2025.md
│   │   └── HANDOFF 2 — Pipeline Dengue Brasil 2000–2025.md
│   └── Mapa.canvas
│
└── Datasets do Artigo Dengue/
    ├── base_analitica_dengue_2000_2025.parquet            (principal, 1.394 MB)
    ├── base_analitica_dengue_2000_2025_v1_backup.parquet  (75 cols, 1.360 MB)
    ├── base_analitica_dengue_2000_2025_v2_backup.parquet  (79 cols, 1.373 MB)
    ├── base_analitica_dengue_2000_2025_v3_backup.parquet  (80 cols; col_hash ≠ principal)
    ├── brdwgd_semanal_2020_2024.parquet                   (intermediario, 1.051.785 linhas)
    ├── sinan_semanal_agregado.parquet                     (intermediario, 1.323.461 linhas)
    ├── fase1_pib_2022_2023.py                             (scripts na raiz desta pasta)
    ├── fase2_merge_brdwgd.py
    ├── fase2b_hargreaves.py
    ├── fase3_merge_pib.py
    ├── merge_final.py
    ├── verificar_pos_promocao.py
    ├── diagnostico_dataset.py
    ├── baixar_brdwgd_zenodo.py
    ├── ...                                                (demais scripts .py / .R)
    │
    ├── DATASET DENGUE/
    │   └── sinan_dengue_2000_2025_harmonizado.parquet
    │
    ├── DATASET POPULAÇÃO/
    │   └── dados_populacao_parquet/
    │       ├── pop_brasil_2000_2025.parquet
    │       ├── pop_mun_ano.parquet
    │       ├── pop_mun_ano_sexo.parquet
    │       └── pop_mun_ano_faixa.parquet
    │
    ├── DATASET CLIMA/
    │   ├── brdwgd_zenodo/                                 (6 Parquets, 11,6 GB)
    │   │   ├── Tmax_3.2.3.parquet
    │   │   ├── Tmin_3.2.3.parquet
    │   │   ├── pr_3.2.3.parquet
    │   │   ├── RH_3.2.3.parquet
    │   │   ├── Rs_3.2.3.parquet
    │   │   └── ETo_3.2.3.parquet
    │   └── parquets/
    │       ├── dados_clima_brdwgd_diario.parquet
    │       ├── dados_clima_nasa_diario.parquet
    │       ├── dados_clima_nasa_retry.parquet
    │       ├── dados_clima_diario_unificado.parquet
    │       ├── dados_clima_semanal.parquet
    │       └── municipios_coords.csv                      (5.571 linhas, lat/lon)
    │
    └── DATASET SOCIOAMBIENTAL/
        ├── pib_municipal_anual.parquet                    (SIDRA 5938, 2002-2021)
        ├── pib_2022_2023.parquet                          (IBGE FTP, 2022-2023)
        ├── idhm_municipal.parquet
        ├── gini_municipal.parquet
        ├── densidade_demografica.parquet
        └── municipio_uf_regiao.parquet
```

### 3.2 Notas sobre a estrutura

- Os 4 arquivos `base_analitica_*.parquet` ficam em `Datasets do Artigo Dengue/`. O principal é o ativo; os demais são pontos de restauração.
- Os Parquets intermediários (`brdwgd_semanal`, `sinan_semanal`) podem ser recriados a partir das fontes, mas são mantidos para auditoria.
- A pasta `DATASET CLIMA/brdwgd_zenodo/` contém os 6 Parquets baixados do Zenodo (~11,6 GB). Podem ser recriados com `baixar_brdwgd_zenodo.py --all`.
- A documentação viva está em `Artigos Dengue/docs/`. Os HANDOFFs originais estão em `Artigos Dengue/historico/` (D-06 closed; não usar `_docs`/`_historico`).
- Os scripts do pipeline ficam na raiz de `Datasets do Artigo Dengue/` (não há pasta `scripts/` separada), organizados por fase (fase1, fase2, fase2b, fase3) mais os auxiliares. Versões SUPERSEDED estão em `_superseded/` — **não rodar**.
- `pib_2022_2023.parquet` vive em `DATASET SOCIOAMBIENTAL/` (não na raiz). `fase1`/`fase3` já usam esse path. Confirmação metadata: [[08 - CONFIRMAÇÃO DE ARTEFATOS]].
- **Paths**: scripts resolvem `BASE_DIR` via `Path(__file__)` (D-09 closed). **Não** criar junction para `C:\Users\roche\Documents\Datasets…`. Rodar a partir do clone.
- **Env**: `pip install -r requirements.txt` na raiz do repositório.

---

## 4. Ordem de execução

### 4.1 Pipeline completo (do zero)

A ordem abaixo assume que todas as fontes primárias serão baixadas novamente. Tempo total estimado: 8-12 horas.

**Etapa 1 — SINAN (2-3h)**

> **D-03 closed:** passo on-disk = `DATASET DENGUE/baixar_sinan_ftp.py`. `extract_sinan_dengue.py` está **MISSING** — não usar como comando. CWD típico = `Datasets do Artigo Dengue/` (ou paths relativos ao script).

```powershell
python "DATASET DENGUE/baixar_sinan_ftp.py"
python "DATASET DENGUE/dbf_para_parquet_streaming.py"
python "DATASET DENGUE/harmonizar_sinan.py"
python "DATASET DENGUE/consolidar_sinan.py"
python reconstruir_sinan_v3.py
```

Saídas: `sinan_dengue_2000_2025_harmonizado.parquet`, `sinan_semanal_agregado.parquet`.

**Etapa 2 — População (5 min)**

```powershell
python baixar_populacao_ftp.py
python processar_populacao.py
```

Saídas: `pop_brasil_2000_2025.parquet`, `pop_mun_ano.parquet` e derivados.

**Etapa 3 — Clima (5-7h, gargalo)**

```powershell
# BR-DWGD original via R (4-6h)
& "C:\Program Files\R\R-4.6.1\bin\Rscript.exe" extrair_clima_brdwgd.R
python corrigir_pr_faltante_v3_geografico.py

# BR-DWGD Zenodo (1h)
python baixar_brdwgd_zenodo.py --all

# NASA POWER (3-5h)
python baixar_nasa_power.py
python retry_nasa_power.py
```

Saídas: `dados_clima_brdwgd_diario.parquet`, `dados_clima_nasa_diario.parquet`, `dados_clima_nasa_retry.parquet`, `brdwgd_zenodo/*.parquet`.

**Etapa 4 — Unificar clima e agregar (30 min)**

```powershell
python unificar_clima.py
python agregar_clima_semanal_v2.py
```

Saídas: `dados_clima_diario_unificado.parquet`, `dados_clima_semanal.parquet`.

**Etapa 5 — Socioambiental (10 min)**

```powershell
python extrair_pib_sidra.py
python extrair_idhm_odata.py
python extrair_gini_odata.py
python densidade_demografica.py
python uf_regiao_municipios.py
```

Saídas: `pib_municipal_anual.parquet`, `idhm_municipal.parquet`, `gini_municipal.parquet`, `densidade_demografica.parquet`, `municipio_uf_regiao.parquet`.

**Etapa 6 — Base analítica v1 (30 min)**

```powershell
python merge_final.py
python validacao_v3.py
```

Saída: `base_analitica_dengue_2000_2025.parquet` (75 colunas).

**Etapa 7 — Fase 1: PIB 2022-2023 (5 min)**

```powershell
python fase1_pib_2022_2023.py
```

Saída: `pib_2022_2023.parquet` (11.140 linhas).

**Etapa 8 — Fase 2: merge BR-DWGD Zenodo (1 min)**

```powershell
python fase2_merge_brdwgd.py
```

Saída: `base_analitica_dengue_2000_2025_v2.parquet` (79 colunas).

**Etapa 9 — Fase 3: merge PIB 2022-2023 (1 min)**

```powershell
python fase3_merge_pib.py
```

Saída: `base_analitica_dengue_2000_2025_v3.parquet` (80 colunas).

**Etapa 10 — Fase 2b: Hargreaves calibrado (2 min)**

```powershell
python fase2b_hargreaves.py
```

Saída: `base_analitica_dengue_2000_2025_v4.parquet` (80 colunas).

**Etapa 11 — Promover v4 a principal (30 s)**

```powershell
Rename-Item "base_analitica_dengue_2000_2025.parquet" "base_analitica_dengue_2000_2025_v1_backup.parquet" -ErrorAction SilentlyContinue
Rename-Item "base_analitica_dengue_2000_2025_v2.parquet" "base_analitica_dengue_2000_2025_v2_backup.parquet" -ErrorAction SilentlyContinue
Rename-Item "base_analitica_dengue_2000_2025_v3.parquet" "base_analitica_dengue_2000_2025_v3_backup.parquet" -ErrorAction SilentlyContinue
Rename-Item "base_analitica_dengue_2000_2025_v4.parquet" "base_analitica_dengue_2000_2025.parquet"
```

**Etapa 12 — Verificação final (30 s)**

```powershell
python verificar_pos_promocao.py
```

### 4.2 Pipeline parcial (retomar de um backup)

Se você só precisa refazer uma fase específica, a ordem é:

- Para refazer a Fase 2: `fase2_merge_brdwgd.py` (a partir do `_v1_backup`).
- Para refazer a Fase 3: `fase3_merge_pib.py` (a partir do `_v2_backup`).
- Para refazer a Fase 2b: `fase2b_hargreaves.py` (a partir do `_v3_backup`).

Cada script faz merge sobre a base principal, então é necessário restaurar o backup apropriado antes de rodar. Exemplo para refazer a Fase 3:

```powershell
Copy-Item "base_analitica_dengue_2000_2025_v2_backup.parquet" "base_analitica_dengue_2000_2025.parquet" -Force
python fase3_merge_pib.py
python fase2b_hargreaves.py
```

---

## 5. Tempos de execução

| Etapa | Tempo estimado | Observação |
|---|---|---|
| Baixar SINAN (26 arquivos) | 30-60 min | Depende da conexão |
| Processar SINAN (26M registros) | 1-2h | Gargalo de I/O |
| Harmonizar SINAN | 10 min | |
| Consolidar SINAN | 5 min | |
| Reconstruir SINAN agregado | 5 min | |
| Baixar população | 5 min | |
| Processar população | 2 min | |
| Extrair BR-DWGD original (R) | 4-6h | Gargalo principal |
| Corrigir pr faltante | 5 min | |
| Baixar BR-DWGD Zenodo | 1h | ~12 GB de download |
| Baixar NASA POWER | 3-5h | Rate limit ~30 req/min |
| Unificar clima | 15 min | |
| Agregar clima semanal | 5 min | |
| Extrair socioambiental | 10 min | |
| Merge final v1 | 5 min | |
| Fase 1 (PIB 2022-2023) | 2 min | Download 20 MB + parse |
| Fase 2 (merge BR-DWGD) | 30 s | |
| Fase 3 (merge PIB) | 30 s | |
| Fase 2b (Hargreaves) | 2 min | Inclui validação e calibração |
| Promover v4 | 30 s | |
| Verificar pós-promoção | 30 s | |

O tempo total do pipeline completo (do zero) é de aproximadamente 8-12 horas, dominado pela extração do BR-DWGD via R (4-6h) e pelos downloads NASA POWER (3-5h) e BR-DWGD Zenodo (1h).

A partir da Fase 1 (com as fontes já em disco), o pipeline completo leva ~5 min.

---

## 6. Como validar o resultado

### 6.1 Checklist pós-execução

Após rodar o pipeline (ou uma fase específica), verificar:

| Verificação | Comando | Esperado |
|---|---|---|
| Row count | `SELECT count(*) FROM read_parquet('base...')` | 7.604.415 |
| Casos confirmados | `SELECT SUM(casos_confirmados) FROM read_parquet('base...')` | 21.587.091 |
| Colunas | `DESCRIBE SELECT * FROM read_parquet('base...')` | 80 (v4) |
| `eto_source` sem `unknown` | `SELECT count(*) FROM base WHERE eto_source='unknown'` | 0 |
| Distribuição `eto_source` | ver [[04 - DICIONÁRIO DE DADOS]] | 5 valores |
| Incidência 2024 | ver [[00 - ESTADO ATUAL DO DATASET]] | 2.829/100k |
| `pib_source` 2022-2023 | `SELECT count(*) FROM base WHERE pib_source='ibge_2022_2023'` | 584.850 |

### 6.2 Script de verificação

O script `verificar_pos_promocao.py` faz todas essas verificações e imprime um resumo. Uso:

```powershell
python verificar_pos_promocao.py
```

Saída esperada:

```
Principal: 80 cols, 7,604,415 linhas, 21,587,091 casos
Distribuicao eto_source:
  brdwgd_original              6,016,680
  brdwgd_zenodo                1,051,407
  hargreaves_calibrado           525,186
  missing_2024_2025                5,571
  missing_brdwgd_gap               5,571
```

### 6.3 Validação da calibração Hargreaves

Se a Fase 2b foi rodada, verificar:

| Métrica | Esperado |
|---|---|
| R² raw | 0,4216 |
| R² calibrado | 0,8015 |
| MAPE calibrado | 10,22% |
| Bias calibrado | 0,00% |
| Coeficientes | `a=-1,8651`, `b=0,9077` |
| R² out-of-sample (2023-2024) | 0,8166 |

Esses valores devem aparecer na saída do `fase2b_hargreaves.py`.

---

## 7. Como restaurar de um backup

### 7.1 Quando restaurar

- Se uma fase falhou e deixou a base principal em estado inconsistente.
- Se você quer refazer uma fase específica a partir do estado anterior.
- Se você suspeita que um merge corrompeu os dados.

### 7.2 Qual backup usar

| Situação | Backup recomendado |
|---|---|
| Base principal corrompida | `_v3_backup` (mais recente antes do Hargreaves) |
| Refazer Fase 2b (Hargreaves) | `_v3_backup` |
| Refazer Fase 3 (PIB) | `_v2_backup` |
| Refazer Fase 2 (BR-DWGD) | `_v1_backup` |
| Refazer pipeline completo | `_v1_backup` ou baixar tudo de novo |

### 7.3 Procedimento

```powershell
# 1. Fazer backup do estado atual (opcional, mas recomendado)
Copy-Item "base_analitica_dengue_2000_2025.parquet" "base_analitica_dengue_2000_2025_current.parquet"

# 2. Restaurar o backup desejado
Copy-Item "base_analitica_dengue_2000_2025_v3_backup.parquet" "base_analitica_dengue_2000_2025.parquet" -Force

# 3. Verificar que restaurou corretamente
python verificar_pos_promocao.py

# 4. Refazer a fase desejada
python fase2b_hargreaves.py
```

### 7.4 Backups como "save states"

Os backups não são versões "obsoletas" — são **save states** em pontos-chave do pipeline. Mantenha todos até o artigo ser publicado, e considere arquivar em nuvem ou HD externo após isso.

---

## 8. Troubleshooting

### 8.1 Erros comuns do Python/DuckDB

**`UnicodeEncodeError: 'charmap' codec can't encode character`**
- **Causa**: PowerShell no Windows usa `cp1252`, que não suporta alguns caracteres (ex: `⚠`).
- **Solução**: usar apenas ASCII nos `print()`. Se o script tiver caracteres especiais, rodar com `chcp 65001` antes (muda o code page para UTF-8).

**`BinderException: Referenced column "X" not found`**
- **Causa**: a coluna não existe no Parquet ou o nome está errado.
- **Solução**: verificar o schema (`DESCRIBE SELECT * FROM read_parquet('...')`) e ajustar o nome.

**`BinderException: Referenced column "n" not found in FROM clause`**
- **Causa**: `ORDER BY n` sem `AS n` na query.
- **Solução**: adicionar `AS n` no `SELECT` (bug documentado na seção 8.2 de [[02 - DECISÕES E LIMITAÇÕES]]).

**`duckdb.IOException: Cannot open file`**
- **Causa**: arquivo em uso por outro processo (VS Code, outro script).
- **Solução**: fechar o VS Code ou aguardar o processo terminar.

**`MemoryError` ou `out of memory`**
- **Causa**: DuckDB excedeu o limite de RAM.
- **Solução**: adicionar `SET memory_limit='6GB'` (ou valor menor) no início do script. Fechar outros aplicativos.

**`pd.concat em 26M registros`**
- **Causa**: tentar carregar tudo em memória.
- **Solução**: usar `pyarrow.parquet.ParquetWriter` em chunks. Documentado na seção 8.1 de [[02 - DECISÕES E LIMITAÇÕES]].

### 8.2 Erros comuns do R

**`Rscript não é reconhecido`**
- **Causa**: R não está no PATH.
- **Solução**: usar caminho completo (`C:\Program Files\R\R-4.6.1\bin\Rscript.exe`) ou adicionar ao PATH.

**`brclimr retorna VAZIO para todas as datas`**
- **Causa**: problema de conexão do DuckDB com os Parquets do Zenodo.
- **Solução**: baixar os Parquets diretamente (script `baixar_brdwgd_zenodo.py`), não usar o `brclimr` para 2024+.

**`install.packages('brclimr')` falha**
- **Causa**: dependência faltando (arrow, terra).
- **Solução**: `install.packages(c('arrow', 'dplyr', 'terra'))` antes.

### 8.3 Erros comuns do download

**`requests.exceptions.ConnectionError`**
- **Causa**: internet instável ou servidor fora do ar.
- **Solução**: retry (scripts já fazem isso automaticamente em alguns casos). Se persistir, verificar conexão.

**`404 Not Found`**
- **Causa**: URL errada ou recurso movido.
- **Solução**: verificar URL manualmente no navegador. Para o IBGE PIB, a URL correta é `https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/base_de_dados_2010_2023_xlsx.zip`.

**`Content-Length != downloaded`**
- **Causa**: download interrompido.
- **Solução**: rodar de novo (o script `baixar_brdwgd_zenodo.py` suporta resume).

### 8.4 Erros de rename no Windows

**`Cannot create a file when that file already exists`**
- **Causa**: o destino do rename já existe.
- **Solução**: usar nome alternativo (`_v2_backup2.parquet`, etc.) ou remover o destino antes.

**`Cannot rename because the item does not exist`**
- **Causa**: o arquivo de origem não existe (pode ter sido renomeado antes).
- **Solução**: verificar com `Get-ChildItem -Filter "base_analitica*"`.

### 8.5 Validação falhou

Se um check do `verificar_pos_promocao.py` falhar:

| Check | Possível causa | Solução |
|---|---|---|
| Row count != 7.604.415 | Merge corrompeu | Restaurar do backup |
| Casos != 21.587.091 | Merge corrompeu | Restaurar do backup |
| Colunas != 80 | Fase não rodou | Rodar a fase |
| `eto_source='unknown'` | Bug do CASE | Rodar fase2 de novo |
| `pib_source` 2022-2023 != 584.850 | Fase 3 não rodou | Rodar fase3 de novo |

---

## 9. Notas sobre ambiente

### 9.1 Windows + PowerShell

O pipeline foi desenvolvido e executado em Windows 10/11 com PowerShell. Alguns comandos podem diferir em Linux/macOS:

- **Renomear arquivos**: `Rename-Item` no PowerShell; `mv` no Linux.
- **Caminhos**: relativos à raiz do repositório neste guia; no SO, use o separador nativo (`\` no Windows; `/` no Linux).
- **Encoding**: `cp1252` no Windows; `UTF-8` no Linux. Os scripts usam ASCII nos `print()` para evitar problemas.

### 9.2 Python 3.14

O Python 3.14 é recente (out/2025). Se houver problemas de compatibilidade com bibliotecas, considerar usar Python 3.11 ou 3.12 (mais estáveis para bibliotecas científicas).

### 9.3 DuckDB 1.5.6

O DuckDB 1.5.6 suporta todas as features usadas (`* EXCLUDE`, `read_parquet`, `COPY TO`, `WINDOW`). Versões anteriores (< 0.8) podem não suportar `* EXCLUDE`.

---

## 10. Materiais suplementares

Os seguintes arquivos são disponibilizados como material suplementar (a serem publicados com o artigo):

- **Dicionário de dados**: [[04 - DICIONÁRIO DE DADOS]]
- **Mapa de imputação de pr**: `Datasets do Artigo Dengue/DATASET CLIMA/parquets/mapa_imputacao_pr.csv` (32 municípios)
- **Scripts**: raiz de `Datasets do Artigo Dengue/`
- **Logs de validação**: saídas de `verificar_pos_promocao.py`, `validacao_v3.py`, `fase2b_hargreaves.py`
- **Base analítica**: `Datasets do Artigo Dengue/base_analitica_dengue_2000_2025.parquet`

Os dados brutos estão disponíveis nas fontes originais (ver [[01 - MATERIAIS E MÉTODOS]], seção 10.4).

---

## 11. Notas de versão

| Versão | Data | Mudanças |
|---|---|---|
| 1.1 | 07/12/2026 | Paths relativos / sem junction; `baixar_sinan_ftp` (não `extract_*`); `requirements.txt`; backup v3=80; D-03/D-06/D-09 closed. |
| 1.0 | 10/11/2026 | Documento inicial, consolidando todo o guia operacional |

Este documento deve ser atualizado quando:
- Um script for adicionado ou removido
- Um erro novo for identificado e corrigido
- Uma dependência for atualizada
- Um backup for criado ou removido
- Um procedimento for alterado

Para contexto sobre o estado geral da base, consultar [[00 - ESTADO ATUAL DO DATASET]]. Para os métodos, consultar [[01 - MATERIAIS E MÉTODOS]]. Para as decisões, consultar [[02 - DECISÕES E LIMITAÇÕES]]. Para a descrição das colunas, consultar [[04 - DICIONÁRIO DE DADOS]].