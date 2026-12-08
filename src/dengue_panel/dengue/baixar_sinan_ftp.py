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
Extração direta dos microdados do SINAN Dengue (2000–2025) via FTP do DATASUS.
Baixa os arquivos .dbc brutos e usa o PySUS apenas para leitura local.
"""

import os
import ftplib
import pandas as pd
# ── Configurações ──────────────────────────────────────────────
ANOS = list(range(2000, 2026))
DIR_SAIDA = RAW_DENGUE / "dados_sinan_dengue_ftp"
DIR_SAIDA.mkdir(exist_ok=True)

FTP_HOST = "ftp.datasus.gov.br"
FTP_DIR = "/dissemin/publicos/SINAN/DADOS/FINAIS/"

# ── Download via FTP ───────────────────────────────────────────
def baixar_arquivos_ftp():
    print(f"Conectando ao FTP {FTP_HOST} ...")
    ftp = ftplib.FTP(FTP_HOST, timeout=120)
    ftp.login()  # acesso anônimo
    ftp.cwd(FTP_DIR)
    print(f"Diretório atual: {ftp.pwd()}")

    arquivos_baixados = []

    for ano in ANOS:
        # Padrão do arquivo: DENGBR + dois últimos dígitos do ano + .dbc
        sufixo = str(ano)[-2:]
        nome_arquivo = f"DENGBR{sufixo}.dbc"
        caminho_local = DIR_SAIDA / nome_arquivo

        if caminho_local.exists():
            print(f"  ✓ {nome_arquivo} já existe, pulando.")
            arquivos_baixados.append(caminho_local)
            continue

        try:
            print(f"  → Baixando {nome_arquivo} ...")
            with open(caminho_local, "wb") as f:
                ftp.retrbinary(f"RETR {nome_arquivo}", f.write)
            tamanho = caminho_local.stat().st_size / (1024 * 1024)
            print(f"    ✓ {nome_arquivo} ({tamanho:.1f} MB)")
            arquivos_baixados.append(caminho_local)
        except ftplib.error_perm as e:
            print(f"    ✗ {nome_arquivo} não disponível no FTP: {e}")
        except Exception as e:
            print(f"    ✗ Falha em {nome_arquivo}: {type(e).__name__} — {e}")

    ftp.quit()
    return arquivos_baixados

# ── Leitura local com PySUS ────────────────────────────────────
def ler_arquivos_locais(arquivos):
    """
    Usa o PySUS para ler os arquivos .dbc já baixados.
    Retorna um DataFrame consolidado.
    """
    import pysus

    frames = []
    for caminho in arquivos:
        try:
            print(f"  → Lendo {caminho.name} ...")
            # O PySUS consegue ler .dbc local via load()
            # A função exata depende da versão, mas `pysus.api.extensions.DBC`
            # costuma funcionar. Como fallback, tentamos `pysus.read_dbc`.
            if hasattr(pysus, "read_dbc"):
                df = pysus.read_dbc(str(caminho))
            else:
                # Tenta o wrapper de extensão
                from pysus.api.extensions import DBC
                df = DBC(str(caminho)).load()

            if df is not None and not df.empty:
                # Adiciona coluna de ano de referência
                df["ano_arquivo"] = int(caminho.stem[-2:]) + 2000
                frames.append(df)
                print(f"    ✓ {len(df):,} registros, {df.shape[1]} colunas.")
            else:
                print(f"    ⚠ {caminho.name} retornou vazio.")
        except Exception as e:
            print(f"    ✗ Erro ao ler {caminho.name}: {type(e).__name__} — {e}")

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True, sort=False)

# ── Pipeline principal ─────────────────────────────────────────
def main():
    # 1. Download
    arquivos = baixar_arquivos_ftp()

    if not arquivos:
        print("\n❌ Nenhum arquivo foi baixado. Verifique a conexão ou o caminho no FTP.")
        return

    print(f"\n{len(arquivos)} arquivos baixados. Iniciando leitura...")

    # 2. Leitura
    base = ler_arquivos_locais(arquivos)

    if base.empty:
        print("\n❌ Nenhum dado pôde ser lido.")
        return

    # 3. Salvamento
    caminho_saida = DIR_SAIDA / "sinan_dengue_2000_2025.parquet"
    print(f"\nSalvando base consolidada em {caminho_saida} ...")
    base.to_parquet(caminho_saida, index=False)
    print(f"  ✓ {len(base):,} registros, {base.shape[1]} colunas.")

    # 4. Relatório
    print("\n" + "=" * 60)
    print("RELATÓRIO FINAL")
    print("=" * 60)
    print(f"Arquivos processados : {len(arquivos)}")
    print(f"Total de registros   : {len(base):,}")
    print(f"Colunas disponíveis  : {base.shape[1]}")
    print(f"Anos presentes       : {sorted(base['ano_arquivo'].unique())}")
    print(f"\nArquivo final: {caminho_saida.resolve()}")

if __name__ == "__main__":
    main()