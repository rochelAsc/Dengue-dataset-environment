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
Baixa IDHM municipal via API OData do Ipeadata (série ADH_IDHM).
Se falhar, tenta baixar o XLSX do Atlas com headers de navegador.
"""

import requests
import pandas as pd
DIR_DADOS = BASE_DIR / 'raw' / 'socio'
DIR_DADOS.mkdir(parents=True, exist_ok=True)
ARQ_SAIDA = DIR_DADOS / "idhm_municipal.parquet"

BASE_URL = "http://www.ipeadata.gov.br/api/odata4"
SERID = "ADH_IDHM"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept": "application/json",
}

def baixar_via_odata():
    """Baixa a série ADH_IDHM com TERCODIGO via API OData."""
    url = f"{BASE_URL}/ValoresSerie(SERCODIGO='{SERID}')"
    print(f"→ GET {url}")

    todos = []
    next_url = url
    while next_url:
        resp = requests.get(next_url, headers=HEADERS, timeout=300)
        resp.raise_for_status()
        data = resp.json()
        valores = data.get("value", [])
        todos.extend(valores)
        next_url = data.get("@odata.nextLink")
        if next_url:
            print(f"  Próxima página... total acumulado: {len(todos):,}")
        else:
            print(f"  Fim. Total: {len(todos):,}")

    if not todos:
        return None

    df = pd.DataFrame(todos)
    print(f"\nColunas: {df.columns.tolist()}")

    # Verifica se TERCODIGO está presente
    if "TERCODIGO" not in df.columns:
        print("⚠ TERCODIGO não encontrado na resposta.")
        return None

    df = df.rename(columns={
        "TERCODIGO": "cod_mun",
        "VALVALOR": "idhm",
        "VALDATA": "data",
        "NIVNOME": "nivel",
    })

    # Filtra apenas municípios
    if "nivel" in df.columns:
        antes = len(df)
        df = df[df["nivel"].str.upper().str.contains("MUNIC", na=False)]
        print(f"  Filtrado para municípios: {len(df):,} (de {antes:,})")

    df["cod_mun"] = df["cod_mun"].astype(str).str.replace(r"\D", "", regex=True).str.zfill(7)
    df["ano"] = pd.to_datetime(df["data"], errors="coerce").dt.year
    df["idhm"] = pd.to_numeric(df["idhm"], errors="coerce")
    df = df.dropna(subset=["cod_mun", "ano", "idhm"])
    df = df[df["cod_mun"].str.len() == 7]
    df = df.drop_duplicates(subset=["cod_mun", "ano"])
    df = df.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

    return df[["cod_mun", "ano", "idhm"]]

def baixar_xlsx_atlas():
    """Fallback: baixa o XLSX do Atlas com headers de navegador."""
    url = "http://www.atlasbrasil.org.br/2013/data/rawData/atlas2013_dadosbrutos_pt.xlsx"
    arq = DIR_DADOS / "atlas2013_dadosbrutos_pt.xlsx"

    if arq.exists():
        print(f"✓ {arq.name} já existe.")
        return arq

    print(f"→ Tentando baixar XLSX do Atlas: {url}")
    try:
        r = requests.get(url, headers=HEADERS, timeout=180, stream=True, allow_redirects=True)
        r.raise_for_status()
        with open(arq, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"  ✓ Baixado: {arq.stat().st_size / 1024**2:.1f} MB")
        return arq
    except Exception as e:
        print(f"  ✗ Falha: {e}")
        return None

def processar_xlsx(arq):
    """Extrai IDHM e Gini do XLSX do Atlas."""
    print(f"Lendo {arq.name} ...")
    xls = pd.ExcelFile(arq, engine="openpyxl")
    aba = "MUN 91-00-10"
    if aba not in xls.sheet_names:
        aba = [s for s in xls.sheet_names if "MUN" in s.upper()][0]
    df = pd.read_excel(arq, sheet_name=aba, engine="openpyxl")
    print(f"  Shape bruto: {df.shape}")

    # Encontra coluna de código municipal
    col_cod = None
    for c in df.columns:
        if "CODMUN" in str(c).upper() or "CÓD" in str(c).upper():
            col_cod = c
            break
    if col_cod is None:
        print(f"⚠ Coluna de código não encontrada: {df.columns.tolist()[:20]}")
        return None

    # Identifica colunas de IDHM por ano
    colunas_idhm = {}
    for c in df.columns:
        cu = str(c).upper()
        if "IDHM" in cu and "20" in cu:
            # Tenta extrair o ano
            for ano in [1991, 2000, 2010]:
                if str(ano) in cu:
                    colunas_idhm[ano] = c
                    break

    print(f"  Colunas IDHM encontradas: {colunas_idhm}")

    # Derrete para formato longo
    frames = []
    for ano, col in colunas_idhm.items():
        sub = df[[col_cod, col]].copy()
        sub.columns = ["cod_mun", "idhm"]
        sub["ano"] = ano
        frames.append(sub)

    if not frames:
        return None

    resultado = pd.concat(frames, ignore_index=True)
    resultado["cod_mun"] = resultado["cod_mun"].astype(str).str.zfill(7)
    resultado["idhm"] = pd.to_numeric(resultado["idhm"], errors="coerce")
    resultado = resultado.dropna(subset=["cod_mun", "idhm"])
    resultado = resultado[resultado["cod_mun"].str.len() == 7]
    resultado = resultado.sort_values(["cod_mun", "ano"]).reset_index(drop=True)
    return resultado

def main():
    # Tentativa 1: API OData
    print("=" * 60)
    print("TENTATIVA 1: API OData do Ipeadata (série ADH_IDHM)")
    print("=" * 60)
    df = baixar_via_odata()

    # Tentativa 2: XLSX do Atlas
    if df is None or df.empty:
        print("\n" + "=" * 60)
        print("TENTATIVA 2: XLSX do Atlas")
        print("=" * 60)
        arq = baixar_xlsx_atlas()
        if arq:
            df = processar_xlsx(arq)

    if df is None or df.empty:
        print("\n❌ Todas as tentativas falharam.")
        print("   Baixe manualmente: http://www.atlasbrasil.org.br/2013/pt/download/")
        return

    print(f"\n✓ Shape final: {df.shape}")
    print(f"  Municípios: {df['cod_mun'].nunique():,}")
    print(f"  Anos: {sorted(df['ano'].unique())}")
    print(f"  IDHM: min={df['idhm'].min():.3f}, max={df['idhm'].max():.3f}")

    df.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print(f"\n✓ Salvo em: {ARQ_SAIDA}")

if __name__ == "__main__":
    main()