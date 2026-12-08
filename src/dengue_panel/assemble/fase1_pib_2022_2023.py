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
fase1_pib_2022_2023.py (v4)
=========================================
Baixa, inspeciona, parseia e valida o PIB municipal 2022-2023 do IBGE.
Prioriza base_de_dados_2010_2023_xlsx.zip (base completa, nao o Top 100).

Uso:
    python fase1_pib_2022_2023.py --dry-run
    python fase1_pib_2022_2023.py
"""

import argparse
import io
import re
import sys
import unicodedata
import zipfile
import pandas as pd
import requests

OUT_PARQUET = BASE_DIR / "raw" / "socio" / "pib_2022_2023.parquet"
EXISTING_PIB = BASE_DIR / "raw" / "socio" / "pib_municipal_anual.parquet"

TIMEOUT = 240
UA = {"User-Agent": "Mozilla/5.0 (compatible; DenguePipeline/4.0)"}

DIRS_CANDIDATOS = [
    "https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/base/",
    "https://ftp.ibge.gov.br/Pib_Municipios/2022_2023/xlsx/",
]

# Faixas de referencia PIB Brasil (mil reais, precos correntes)
PIB_BRASIL_REF = {
    2021: (8_400_000_000, 9_100_000_000),
    2022: (9_500_000_000, 10_500_000_000),
    2023: (10_500_000_000, 11_500_000_000),
}

# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------
def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def norm(s):
    """Normaliza string removendo acentos e maiusculas."""
    s = str(s).upper()
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")

def listar_diretorio(url):
    try:
        r = requests.get(url, timeout=TIMEOUT, headers=UA)
        if r.status_code != 200:
            return []
        return re.findall(r'href="([^"?/][^"]*)"', r.text)
    except Exception:
        return []

def baixar(url):
    print(f"  Baixando: {url}")
    r = requests.get(url, timeout=TIMEOUT, headers=UA)
    r.raise_for_status()
    return r.content, url.split("/")[-1]

def to_float_br(s):
    """Converte numeros no formato PT-BR ou com separador de milhar."""
    if pd.isna(s):
        return None
    s = str(s).strip().replace(" ", "").replace("\xa0", "")
    if s in ("", "-", "...", "..", "X", "x", "NA", "N/A", "*"):
        return None
    if "," in s and "." in s:
        # 69.260,391 -> 69260.391
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        # So virgula: decimal PT-BR
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None

def normalize_cod(s):
    """Normaliza cod_mun para 7 digitos."""
    if pd.isna(s):
        return None
    s = str(s).strip()
    if s.endswith(".0"):
        s = s[:-2]
    digits = re.sub(r"\D", "", s)
    return digits.zfill(7) if digits else None

def find_col(df, requires, excludes=None):
    excludes = excludes or []
    for c in df.columns:
        cu = norm(c)
        if any(norm(e) in cu for e in excludes):
            continue
        if all(norm(r) in cu for r in requires):
            return c
    return None

# ------------------------------------------------------------
# Parse
# ------------------------------------------------------------
def _parse_excel_like(xl, label):
    """Logica comum para XLSX e ODS."""
    print(f"    {label} Sheets ({len(xl.sheet_names)}): {xl.sheet_names}")

    for sheet in xl.sheet_names:
        try:
            df_raw = pd.read_excel(xl, sheet_name=sheet, dtype=str,
                                   header=None, nrows=10)
        except Exception as e:
            print(f"    Sheet '{sheet}': erro -> {e}")
            continue

        print(f"\n    Sheet '{sheet}': top-{len(df_raw)} shape={df_raw.shape}")
        for i in range(len(df_raw)):
            vals = [str(v)[:35] for v in df_raw.iloc[i, :7].tolist()]
            print(f"      [{i}]: {vals}")

        header_row = None
        for i in range(min(10, len(df_raw))):
            row_str = norm(" ".join(
                str(v) for v in df_raw.iloc[i].dropna()))
            if (("MUNIC" in row_str or "COD" in row_str)
                    and ("PIB" in row_str or "PRODUTO" in row_str)):
                header_row = i
                break

        if header_row is None:
            print(f"    Sheet '{sheet}': header nao detectado, pulando")
            continue

        print(f"    -> Header detectado na linha {header_row}")
        df = pd.read_excel(xl, sheet_name=sheet, dtype=str,
                           header=header_row)
        print(f"    Shape: {df.shape}")
        print(f"    Colunas ({len(df.columns)}):")
        for c in list(df.columns)[:30]:
            print(f"      - {c}")
        return df

    raise ValueError("Nenhum sheet com header reconhecivel")

def parse_pib_xlsx(content, nome):
    try:
        xl = pd.ExcelFile(io.BytesIO(content))
    except Exception as e:
        raise ValueError(f"Erro ao abrir xlsx: {e}")
    return _parse_excel_like(xl, "XLSX")

def parse_pib_ods(content, nome):
    try:
        xl = pd.ExcelFile(io.BytesIO(content), engine="odf")
    except ImportError:
        raise ValueError("Falta 'odfpy'. Instale: pip install odfpy")
    except Exception as e:
        raise ValueError(f"Erro ao abrir ods: {e}")
    return _parse_excel_like(xl, "ODS")

# ------------------------------------------------------------
# Extracao de colunas
# ------------------------------------------------------------
def extract_mun_ano_pib(df):
    # cod_mun: requer COD+MUNIC, exclui agregacoes
    col_mun = find_col(
        df, ["COD", "MUNIC"],
        excludes=["MESO", "MICRO", "UF", "REGIA", "NOME"]
    )
    if not col_mun:
        col_mun = find_col(df, ["MUNIC"],
                           excludes=["MESO", "MICRO", "UF", "REGIA", "NOME"])

    # ano
    col_ano = find_col(df, ["ANO"]) or find_col(df, ["PERIODO"])

    # pib total (exclui per capita, variacao, participacao)
    col_pib = find_col(
        df, ["PRODUTO", "INTERNO", "BRUTO"],
        excludes=["PER", "CAPITA", "VARIA", "PARTICIPA", "RANKING"]
    )
    if not col_pib:
        col_pib = find_col(
            df, ["PIB"],
            excludes=["PER", "CAPITA", "VARIA", "PARTICIPA",
                      "RANKING", "PRODUTO"]
        )

    print(f"    cod_mun  -> '{col_mun}'")
    print(f"    ano      -> '{col_ano}'")
    print(f"    pib      -> '{col_pib}'")

    if not all([col_mun, col_ano, col_pib]):
        print("    Colunas disponiveis:")
        for c in df.columns:
            print(f"      - {c}")
        raise ValueError("Colunas nao identificadas")

    df2 = pd.DataFrame({
        "cod_mun": df[col_mun].apply(normalize_cod),
        "ano": pd.to_numeric(df[col_ano], errors="coerce"),
        "pib_mil_reais": df[col_pib].apply(to_float_br),
    })
    df2 = df2.dropna(subset=["cod_mun", "ano", "pib_mil_reais"]).copy()
    df2["ano"] = df2["ano"].astype(int)
    # Filtra anos plausiveis
    df2 = df2[(df2["ano"] >= 2000) & (df2["ano"] <= 2030)]
    df2 = df2.drop_duplicates(subset=["cod_mun", "ano"], keep="first")

    print(f"    Linhas validas: {len(df2)}")
    print(f"    Anos: {sorted(df2['ano'].unique())}")
    print(f"    Muns unicos: {df2['cod_mun'].nunique()}")
    return df2

# ------------------------------------------------------------
# Deteccao de unidade
# ------------------------------------------------------------
def detectar_unidade(df, ref_ano=2022):
    """Se a soma nao estiver em mil reais, corrige."""
    sub = df[df["ano"] == ref_ano]
    if sub.empty:
        print(f"  [AVISO] Ano {ref_ano} ausente, nao da para detectar unidade")
        return df, 1.0
    soma = sub["pib_mil_reais"].sum()
    lo, hi = PIB_BRASIL_REF[ref_ano]

    for factor, label in [
        (1.0, "mil reais (correto)"),
        (1e-3, "reais -> mil reais (/1000)"),
        (1e3, "milhoes -> mil reais (*1000)"),
        (1e-6, "unidade -> mil reais (/1e6)"),
    ]:
        corrigido = soma * factor
        if lo <= corrigido <= hi:
            print(f"  Soma {ref_ano} = {soma:,.0f} -> unidade: {label}")
            if factor != 1.0:
                df = df.copy()
                df["pib_mil_reais"] = df["pib_mil_reais"] * factor
            return df, factor

    print(f"  [AVISO] Soma {ref_ano} = {soma:,.0f} fora de [{lo:,.0f}, {hi:,.0f}]")
    print("  [AVISO] Nao foi possivel detectar unidade automaticamente")
    return df, 1.0

# ------------------------------------------------------------
# Validacoes
# ------------------------------------------------------------
def validar_contra_existente(df_new, existing_path):
    if not existing_path.exists():
        print(f"  [AVISO] {existing_path.name} nao encontrado")
        return
    df_old = pd.read_parquet(existing_path, columns=["ano", "pib_mil_reais"])
    print(f"  {'Ano':<6} {'Soma nova':>20} {'Soma existente':>20} "
          f"{'Ratio':>8} {'Status':>10}")
    print(f"  {'-'*6} {'-'*20} {'-'*20} {'-'*8} {'-'*10}")
    for ano in sorted(df_new["ano"].unique()):
        if ano < 2010 or ano > 2021:
            continue
        s_new = df_new[df_new["ano"] == ano]["pib_mil_reais"].sum()
        s_old = df_old[df_old["ano"] == ano]["pib_mil_reais"].sum()
        if s_old == 0:
            continue
        ratio = s_new / s_old
        status = "OK" if 0.95 <= ratio <= 1.05 else "DIVERGE"
        print(f"  {ano:<6} {s_new:>20,.0f} {s_old:>20,.0f} "
              f"{ratio:>7.3f} {status:>10}")

def validar_referencia(df):
    print(f"  {'Ano':<6} {'Soma':>20} {'Ref min':>20} {'Ref max':>20} "
          f"{'Status':>10}")
    print(f"  {'-'*6} {'-'*20} {'-'*20} {'-'*20} {'-'*10}")
    for ano in sorted(df["ano"].unique()):
        sub = df[df["ano"] == ano]
        soma = sub["pib_mil_reais"].sum()
        ref = PIB_BRASIL_REF.get(ano)
        if not ref:
            print(f"  {ano:<6} {soma:>20,.0f} {'-':>20} {'-':>20} {'?':>10}")
            continue
        lo, hi = ref
        status = "OK" if lo <= soma <= hi else "FORA"
        print(f"  {ano:<6} {soma:>20,.0f} {lo:>20,.0f} {hi:>20,.0f} "
              f"{status:>10}")

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    sep("FASE 1 - PIB 2022-2023 (v4)")

    sep("1. Descoberta de arquivos")
    encontrados = []
    for d in DIRS_CANDIDATOS:
        print(f"\n  {d}")
        for f in listar_diretorio(d):
            if not f.lower().endswith((".zip", ".xlsx", ".ods")):
                continue
            if "indice" in f.lower():
                continue
            # Descarta tabelas Top 100 (nome 'tabelas_completas' sem base)
            if ("tabelas_completas" in f.lower()
                    and not f.lower().startswith("base_de_dados")):
                print(f"    (ignorado: Top 100) {f}")
                continue
            print(f"    - {f}")
            encontrados.append((d, f, d + f))

    if not encontrados:
        print("\n[ERRO] Nenhum arquivo encontrado")
        sys.exit(1)

    def prio(item):
        f = item[1].lower()
        if "base_de_dados_2010_2023_xlsx" in f:
            return 0
        if "base_de_dados_2010_2023_ods" in f:
            return 1
        if "base_de_dados_2010_2023_txt" in f:
            return 2
        if "base_de_dados_2010_2023" in f:
            return 3
        return 99

    ordenados = sorted(encontrados, key=prio)
    print("\n  Ordem de tentativa:")
    for d, f, u in ordenados:
        print(f"    [{prio((d, f, u))}] {f}")

    sep("2. Download e parse")
    df_completo = None
    for d, f, url in ordenados:
        if prio((d, f, url)) == 99:
            continue
        print(f"\n  Tentando: {f}")
        try:
            content, nome = baixar(url)
            print(f"    Baixado: {len(content)/1024:.0f} KB")
        except Exception as e:
            print(f"    [ERRO download] {e}")
            continue

        # Extrai do ZIP (prioriza xlsx > ods > txt)
        if nome.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(content)) as z:
                    print(f"    Conteudo: {z.namelist()}")
                    alvo = None
                    for ext in [".xlsx", ".ods", ".txt", ".csv"]:
                        for fz in z.namelist():
                            if fz.lower().endswith(ext):
                                alvo = fz
                                break
                        if alvo:
                            break
                    if not alvo:
                        print("    [SKIP] ZIP sem arquivo suportado")
                        continue
                    content = z.read(alvo)
                    nome = alvo
                    print(f"    Extraido: {nome} "
                          f"({len(content)/1024:.0f} KB)")
            except Exception as e:
                print(f"    [ERRO unzip] {e}")
                continue

        # Parse
        try:
            if nome.lower().endswith(".xlsx"):
                df_raw = parse_pib_xlsx(content, nome)
            elif nome.lower().endswith(".ods"):
                df_raw = parse_pib_ods(content, nome)
            elif nome.lower().endswith((".txt", ".csv")):
                # TXT fixed-width: pular (layout complexo, ver PDF no ZIP)
                print("    [SKIP] TXT fixed-width: usar XLSX")
                continue
            else:
                print(f"    [SKIP] Formato {nome}")
                continue

            df = extract_mun_ano_pib(df_raw)
            df_completo = df
            anos_disp = set(df["ano"].unique())
            if {2022, 2023}.issubset(anos_disp):
                print(f"    [OK] 2022 e 2023 obtidos!")
                break
            else:
                faltam = [a for a in (2022, 2023) if a not in anos_disp]
                print(f"    [AVISO] Anos faltando: {faltam}")
        except Exception as e:
            print(f"    [ERRO parse] {e}")
            continue

    if df_completo is None:
        print("\n[ERRO FATAL] Nenhum parse bem-sucedido")
        sys.exit(1)

    sep("3. Deteccao de unidade")
    df_completo, fator = detectar_unidade(df_completo, ref_ano=2022)

    sep("4. Validacao cruzada (2010-2021)")
    validar_contra_existente(df_completo, EXISTING_PIB)

    sep("5. Validacao contra PIB Brasil")
    validar_referencia(df_completo[df_completo["ano"].isin([2022, 2023])])

    sep("6. Saida")
    df_out = df_completo[df_completo["ano"].isin([2022, 2023])].copy()
    df_out = df_out.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

    print(f"  Linhas: {len(df_out)}")
    print(f"  Muns unicos: {df_out['cod_mun'].nunique()}")
    for a in [2022, 2023]:
        sub = df_out[df_out["ano"] == a]
        print(f"    {a}: {len(sub)} muns | "
              f"soma={sub['pib_mil_reais'].sum():,.0f}")

    n_dig = df_out["cod_mun"].astype(str).str.len().value_counts()
    print(f"  Digitos cod_mun: {dict(n_dig)}")
    if not all(df_out["cod_mun"].astype(str).str.len() == 7):
        print("  [AVISO] Ha cod_mun com != 7 digitos")

    if args.dry_run:
        print("\n  [DRY-RUN] Nada foi salvo")
    else:
        OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
        df_out.to_parquet(OUT_PARQUET, index=False)
        print(f"\n  [OK] {OUT_PARQUET} "
              f"({OUT_PARQUET.stat().st_size/1024:.0f} KB)")

    sep("FIM DA FASE 1")

if __name__ == "__main__":
    main()