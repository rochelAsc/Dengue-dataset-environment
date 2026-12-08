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
Baixa os arquivos POPSBR*.zip do FTP do DATASUS (Estimativas Populacionais).
Descompacta cada .zip e mantém os arquivos internos.
"""

import ftplib
import zipfile
ANOS = list(range(2000, 2026))
DIR_SAIDA = RAW_POPULATION / "dados_populacao_ftp"
DIR_EXTRAIDOS = RAW_POPULATION / "dados_populacao_extraidos"
DIR_SAIDA.mkdir(exist_ok=True)
DIR_EXTRAIDOS.mkdir(exist_ok=True)

FTP_HOST = "ftp.datasus.gov.br"
FTP_DIR = "/dissemin/publicos/IBGE/POPSVS/"

def baixar_arquivos():
    print(f"Conectando ao FTP {FTP_HOST} ...")
    ftp = ftplib.FTP(FTP_HOST, timeout=180)
    ftp.login()
    ftp.cwd(FTP_DIR)
    print(f"Diretório atual: {ftp.pwd()}\n")

    # Lista o conteúdo do diretório
    arquivos_ftp = []
    ftp.retrlines("LIST", arquivos_ftp.append)
    nomes_no_ftp = set()
    for linha in arquivos_ftp:
        partes = linha.split()
        if partes:
            nomes_no_ftp.add(partes[-1])

    print(f"Total de arquivos no FTP: {len(nomes_no_ftp)}")

    arquivos_baixados = []
    for ano in ANOS:
        sufixo = str(ano)[-2:]
        nome_zip = f"POPSBR{sufixo}.zip"

        if nome_zip not in nomes_no_ftp:
            print(f"  ⚠ {nome_zip} não encontrado no FTP")
            continue

        caminho_zip = DIR_SAIDA / nome_zip
        if not caminho_zip.exists():
            try:
                print(f"  → Baixando {nome_zip} ...")
                with open(caminho_zip, "wb") as f:
                    ftp.retrbinary(f"RETR {nome_zip}", f.write)
                tamanho = caminho_zip.stat().st_size / (1024 * 1024)
                print(f"    ✓ {nome_zip} ({tamanho:.1f} MB)")
            except Exception as e:
                print(f"    ✗ Falha em {nome_zip}: {type(e).__name__} — {e}")
                continue
        else:
            print(f"  ✓ {nome_zip} já existe.")

        # Descompacta
        try:
            destino = DIR_EXTRAIDOS / str(ano)
            destino.mkdir(exist_ok=True)
            with zipfile.ZipFile(caminho_zip, "r") as z:
                membros = z.namelist()
                z.extractall(destino)
                print(f"    → Extraído em {destino}/: {membros}")
            arquivos_baixados.append(caminho_zip)
        except Exception as e:
            print(f"    ✗ Falha ao extrair {nome_zip}: {e}")

    ftp.quit()
    return arquivos_baixados

if __name__ == "__main__":
    arquivos = baixar_arquivos()
    print(f"\n{len(arquivos)} arquivos zip baixados e extraídos.")
    print(f"Zips    : {DIR_SAIDA.resolve()}")
    print(f"Extraídos: {DIR_EXTRAIDOS.resolve()}")