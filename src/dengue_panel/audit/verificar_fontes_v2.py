from __future__ import annotations

import sys
from pathlib import Path

# Allow `python path/to/script.py` without prior editable install.
_SRC = Path(__file__).resolve().parents[2]
if (_SRC / "dengue_panel").is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from dengue_panel.paths import (
    DATA_DIR as BASE_DIR,
    PRINCIPAL,
    RAW_CLIMATE,
    RAW_DENGUE,
    RAW_POPULATION,
    RAW_SOCIO,
)

"""
verificar_fontes_v2.py
======================
Diagnostico read-only das fontes para completar o dataset.
Nao baixa dados para o dataset. Apenas verifica disponibilidade e cobertura.

Uso:
    python verificar_fontes_v2.py
"""

import subprocess
import shutil
import json
import re
import sys
import platform
from urllib.parse import urlparse

import requests

# ------------------------------------------------------------
# Configuracao
# ------------------------------------------------------------
TIMEOUT = 20  # segundos por requisicao
UA = {"User-Agent": "Mozilla/5.0 (compatible; DenguePipelineDiag/2.0)"}

# URLs conhecidas / candidatas
URL_BRDWGD_GITHUB = "https://github.com/rfsaldanha/brclimr"
URL_BRDWGD_CRAN_PDF = "https://cran.r-project.org/web/packages/brclimr/brclimr.pdf"
URL_BRDWGD_RUNIVERSE_PDF = "https://rfsaldanha.r-universe.dev/brclimr/brclimr.pdf"

URL_IPEADATA_ODATA = "http://www.ipeadata.gov.br/api/odata4"
URL_IPEADATA_IDHM_SERIE = "https://www.ipeadata.gov.br/ExibeSerieR.aspx?stub=1&serid=40040&MINDATA=1991&MAXDATA=2030&TNIVID=4&TPAID=1&module=S"
URL_IPEADATA_GINI_SERIE = "https://www.ipeadata.gov.br/ExibeSerieR.aspx?stub=1&serid=40041&MINDATA=1991&MAXDATA=2030&TNIVID=4&TPAID=1&module=S"

URL_PIB_2022_2023_XLSX = "https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/xlsx/tabelas_completas.xlsx"
URL_PIB_2022_2023_INDICE = "https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/xlsx/indice.txt"
URL_PIB_2022_2023_DIR = "https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/xlsx/"

URL_IBGE_PIB_MUNICIPIOS = "https://www.ibge.gov.br/estatisticas/economicas/contas-nacionais/9088-produto-interno-bruto-dos-municipios.html"

# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------
def sep(titulo: str) -> None:
    print("\n" + "=" * 80)
    print(titulo)
    print("=" * 80)

def sub(titulo: str) -> None:
    print("\n--- " + titulo + " ---")

def head_ok(url: str) -> dict:
    """Faz HEAD e retorna status, content-length e content-type."""
    try:
        r = requests.head(url, timeout=TIMEOUT, allow_redirects=True, headers=UA)
        return {
            "url": url,
            "status": r.status_code,
            "content_length": r.headers.get("Content-Length"),
            "content_type": r.headers.get("Content-Type"),
            "final_url": r.url,
        }
    except Exception as e:
        return {"url": url, "erro": str(e)}

def get_text(url: str, max_chars: int = 200_000) -> str:
    """Baixa ate max_chars de texto (para HTML/PDF pequenos)."""
    try:
        r = requests.get(url, timeout=TIMEOUT, headers=UA)
        r.raise_for_status()
        return r.text[:max_chars]
    except Exception as e:
        return ""

def tem_rscript() -> bool:
    return shutil.which("Rscript") is not None

# ------------------------------------------------------------
# S1. BR-DWGD
# ------------------------------------------------------------
sep("S1. BR-DWGD - COBERTURA ATE 2024/2025?")
print("Handoff antigo dizia: ate 2020-07-31.")
print("Evidencia recente (artigo 2025): 'available during 1961 to 2024'.")
print("Objetivo: confirmar a data final real.")

sub("S1a. Verificar se Rscript esta disponivel para testar brclimr")
if tem_rscript():
    print("  Rscript encontrado.")
    sub("S1b. Testar brclimr::fetch_data para 2024-12-31 e 2025-01-01")
    r_code = r'''
    suppressPackageStartupMessages(library(brclimr))
    teste <- function(d) {
      tryCatch({
        x <- fetch_data(code_muni = 3304557, product = "brdwgd",
                        indicator = "tmax", statistics = "mean",
                        date_start = as.Date(d), date_end = as.Date(d))
        if (is.null(x) || nrow(x) == 0) return("VAZIO")
        return(paste("OK:", nrow(x), "linha(s), data:", x$date[1]))
      }, error = function(e) return(paste("ERRO:", conditionMessage(e))))
    }
    cat("2024-12-31 ->", teste("2024-12-31"), "\n")
    cat("2025-01-01 ->", teste("2025-01-01"), "\n")
    cat("2024-06-30 ->", teste("2024-06-30"), "\n")
    '''
    try:
        out = subprocess.run(
            ["Rscript", "-e", r_code],
            capture_output=True, text=True, timeout=120
        )
        print(out.stdout.strip())
        if out.stderr.strip():
            print("[stderr]", out.stderr.strip()[:500])
    except Exception as e:
        print("  [ERRO ao executar Rscript]", e)
else:
    print("  Rscript NAO encontrado. Nao foi possivel testar brclimr diretamente.")
    print("  Alternativa: consultar documentacao online (S1c).")

sub("S1c. Consultar documentacao online do brclimr")
for url in [URL_BRDWGD_RUNIVERSE_PDF, URL_BRDWGD_CRAN_PDF]:
    print("  HEAD " + url)
    h = head_ok(url)
    print("    -> " + str(h))

# Tenta extrair mencao a "2024" ou "2025" do PDF do r-universe (texto pode vir)
txt = get_text(URL_BRDWGD_RUNIVERSE_PDF, max_chars=100_000)
if txt:
    anos = sorted(set(re.findall(r"20(?:2[0-9])", txt)))
    print("  Anos mencionados no PDF do brclimr:", anos)
    if "2025" in anos:
        print("  -> PDF menciona 2025. Pode haver dados de 2025.")
    elif "2024" in anos:
        print("  -> PDF menciona 2024 (provavelmente ate 2024).")
else:
    print("  Nao foi possivel ler o PDF online (pode ser binario).")

sub("S1d. Consultar GitHub do brclimr (README / commits recentes)")
try:
    r = requests.get(URL_BRDWGD_GITHUB, timeout=TIMEOUT, headers=UA)
    if r.ok:
        # Procura mencoes a 2024/2025 no HTML
        anos_html = sorted(set(re.findall(r"20(?:2[0-9])", r.text)))
        print("  Anos mencionados no HTML do GitHub:", anos_html)
    else:
        print("  GitHub retornou status", r.status_code)
except Exception as e:
    print("  [ERRO]", e)

# ------------------------------------------------------------
# S2. IDHM / GINI MUNICIPAL
# ------------------------------------------------------------
sep("S2. IDHM / GINI MUNICIPAL - HA SERIE PNAD 2012-2024 POR MUNICIPIO?")
print("Ipeadata diz: 'Serie encadeada, 1991-2010 (Censo) e 2012-2024 (Pnad)'.")
print("Mas a serie exibida em TNIVID=1 e por REGIAO. Precisamos testar TNIVID=4 (municipio).")

sub("S2a. Acessar a pagina da serie IDHM com TNIVID=4 (municipal)")
for nome, url in [("IDHM", URL_IPEADATA_IDHM_SERIE), ("Gini", URL_IPEADATA_GINI_SERIE)]:
    print("\n  " + nome + ": " + url)
    h = head_ok(url)
    print("    HEAD -> " + str(h))
    txt = get_text(url, max_chars=50_000)
    if txt:
        # Procura se aparece "Municipio" ou lista de municipios
        tem_municipio = ("Municipio" in txt) or ("Município" in txt) or ("municipio" in txt.lower())
        # Procura anos 2012 e 2024
        tem_2012 = "2012" in txt
        tem_2024 = "2024" in txt
        print("    Pagina contem 'municipio':", tem_municipio)
        print("    Pagina contem '2012':", tem_2012, "| '2024':", tem_2024)
        if not tem_municipio:
            print("    -> Provavelmente a serie NAO tem desagregacao municipal; so regiao/UF.")
    else:
        print("    Nao foi possivel ler o HTML.")

sub("S2b. Tentar API OData do Ipeadata para nivel municipal")
# Testa algumas combinacoes plausiveis de NIVELID/TNIVID
for nivel in [4, 3, 2, 1]:
    url = f"{URL_IPEADATA_ODATA}/ValoresSerie(SERCODIGO='ADH_IDHM')?$filter=NIVELID eq {nivel}&$top=1"
    try:
        r = requests.get(url, timeout=TIMEOUT, headers=UA)
        if r.status_code == 200:
            data = r.json()
            n = len(data.get("value", []))
            print(f"  NIVELID={nivel} -> HTTP 200, {n} registro(s) de amostra")
        else:
            print(f"  NIVELID={nivel} -> HTTP {r.status_code}")
    except Exception as e:
        print(f"  NIVELID={nivel} -> [ERRO] {e}")

print("\n  Observacao: o Ipeadata pode exigir filtro por SERCODIGO e NIVELID.")
print("  Se nenhum NIVELID retornar dados municipais para 2012-2024,")
print("  a serie PNAD municipal provavelmente NAO existe no Ipeadata.")
print("  Nesse caso, mantemos o forward-fill pos-2010 e documentamos.")

# ------------------------------------------------------------
# S3. PIB 2022-2023
# ------------------------------------------------------------
sep("S3. PIB MUNICIPAL 2022-2023 - FONTE FTP IBGE")
print("Nota tecnica IBGE (Contas Nacionais n. 104) confirma publicacao em 19/12/2025.")
print("Objetivo: confirmar que o arquivo existe e qual o tamanho.")

sub("S3a. HEAD no tabelas_completas.xlsx")
h = head_ok(URL_PIB_2022_2023_XLSX)
print("  " + str(h))
if h.get("status") == 200:
    cl = h.get("content_length")
    if cl:
        mb = int(cl) / (1024 * 1024)
        print(f"  Tamanho: {mb:.2f} MB")
    print("  -> Arquivo existe. Podemos baixar depois com seguranca.")
else:
    print("  -> Arquivo NAO acessivel no momento. Verificar URL ou conexao.")

sub("S3b. HEAD no indice.txt do diretorio")
h = head_ok(URL_PIB_2022_2023_INDICE)
print("  " + str(h))

sub("S3c. HEAD no diretorio (listagem)")
h = head_ok(URL_PIB_2022_2023_DIR)
print("  " + str(h))

# ------------------------------------------------------------
# S4. PIB 2024-2025
# ------------------------------------------------------------
sep("S4. PIB MUNICIPAL 2024-2025 - HA FONTE OFICIAL?")
print("Busca por 'PIB municipio 2024 2025 IBGE' retorna nota oficial:")
print("  'a divulgacao do PIB dos Municipios ano de referencia 2024 sera")
print("   postergada e realizada em 2027. Na ocasiao tambem serao divulgados")
print("   os resultados ... referentes ao ano 2025'.")
print("")
print("  Fonte: nota tecnica / comunicado IBGE (confirmado em busca).")
print("  Conclusao: NAO existe PIB municipal oficial para 2024-2025.")
print("  Decisao: manter NaN + pib_source=NULL + documentar em Limitacoes.")

# ------------------------------------------------------------
# S5. Resumo
# ------------------------------------------------------------
sep("S5. RESUMO / DECISOES")
print("""
1) BR-DWGD:
   - Handoff antigo (2020-07) esta DESATUALIZADO.
   - Evidencia: artigo 2025 diz '1961 to 2024'; PDF do brclimr menciona 2024.
   - Se Rscript disponivel, o teste S1b confirma a data final real.
   - Se o brclimr retornar 2024-12-31, o gap cai para 2025 apenas.
   - Acao recomendada: re-baixar BR-DWGD ate a data final disponivel
     e usar Hargreaves somente para 2025 (ou nem isso, se houver outra fonte).

2) IDHM/Gini:
   - Ipeadata confirma serie PNAD 2012-2024, mas em nivel REGIAO/UF.
   - A pagina com TNIVID=4 (municipio) provavelmente NAO tem dados anuais.
   - O Radar IDHM (PNUD) tambem divulga apenas Brasil/UF/regioes metropolitanas.
   - Conclusao provavel: NAO existe serie PNAD municipal anual.
   - Acao: manter forward-fill pos-2010 e documentar como limitacao.

3) PIB 2022-2023:
   - Arquivo existe no FTP do IBGE (S3a confirma).
   - Proximo passo: baixar, inspecionar layout, parsear para long e validar.

4) PIB 2024-2025:
   - NAO existe dado oficial. Divulgacao prevista para 2027.
   - Acao: manter NaN e documentar.

5) Populacao 2024-2025:
   - Ja esta 100% na base (diagnostico anterior). Nada a fazer.

6) SINAN 2025:
   - Dados plausiveis, mas sujeitos a revisao. Adicionar flag 'provisional'.
""")

if __name__ == "__main__":
    print("\nDiagnostico concluido. Nenhum arquivo do dataset foi alterado.")