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
baixar_brdwgd_zenodo.py  (v2 - revisado)
=========================================
Baixa os arquivos Parquet do BR-DWGD (zonal statistics) do Zenodo v2.

Registro: https://zenodo.org/records/13906834
Cobertura: 1961-01-01 a 2024-03-20

Uso:
    python baixar_brdwgd_zenodo.py --check
    python baixar_brdwgd_zenodo.py --indicators Tmax,Tmin,pr,RH,Rs,ETo
    python baixar_brdwgd_zenodo.py --all
    python baixar_brdwgd_zenodo.py --verify-only
"""

import argparse
import hashlib
import sys
import time
import requests

OUT_DIR = BASE_DIR / "raw" / "climate" / "brdwgd_zenodo"
OUT_DIR.mkdir(parents=True, exist_ok=True)

ZENODO_RECORD = "13906834"
ZENODO_API = f"https://zenodo.org/api/records/{ZENODO_RECORD}"
ZENODO_FILES = f"https://zenodo.org/records/{ZENODO_RECORD}/files"

# Arquivos esperados (usado para validar contra a API)
ARQUIVOS = {
    "ETo":  "ETo_3.2.3.parquet",
    "pr":   "pr_3.2.3.parquet",
    "RH":   "RH_3.2.3.parquet",
    "Rs":   "Rs_3.2.3.parquet",
    "Tmax": "Tmax_3.2.3.parquet",
    "Tmin": "Tmin_3.2.3.parquet",
    "u2":   "u2_3.2.3.parquet",   # vento (nao usado por padrao)
}

INDICADORES_PADRAO = ["Tmax", "Tmin", "pr", "RH", "Rs", "ETo"]

TIMEOUT = 60
CHUNK = 1024 * 1024
UA = {"User-Agent": "Mozilla/5.0 (compatible; DenguePipeline/2.0)"}

def sep(t):
    print("\n" + "=" * 80 + "\n" + t + "\n" + "=" * 80)

def fetch_zenodo_metadata():
    """Consulta API do Zenodo: {filename: {size, checksum, url}}.
    Retorna None se a API falhar."""
    try:
        r = requests.get(ZENODO_API, timeout=TIMEOUT, headers=UA)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"  [AVISO] API do Zenodo indisponivel: {e}")
        return None

    meta = {}
    for f in data.get("files", []):
        key = f.get("key")
        if not key:
            continue
        meta[key] = {
            "size": f.get("size"),
            "checksum": f.get("checksum", ""),
            "url": (f.get("links", {}).get("self")
                    or f"{ZENODO_FILES}/{key}?download=1"),
        }
    return meta

def verify_md5(path: Path, expected: str) -> bool:
    """Verifica MD5 (formato 'md5:abc' ou 'abc')."""
    expected = expected.replace("md5:", "").strip()
    if not expected:
        return True  # sem checksum = nao pode verificar, assume OK
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest() == expected

def baixar_arquivo(nome: str, meta_entry: dict) -> bool:
    """Download com resume e verificacao MD5."""
    url = meta_entry["url"]
    expected_size = meta_entry["size"]
    expected_md5 = meta_entry.get("checksum", "")
    destino = OUT_DIR / nome

    # Estado local
    if destino.exists():
        local_size = destino.stat().st_size
        if local_size == expected_size:
            print(f"  [VERIFICAR] {nome} ja completo, checando MD5...")
            if verify_md5(destino, expected_md5):
                print(f"  [SKIP] {nome} OK")
                return True
            else:
                print(f"  [CORROMPIDO] MD5 nao bate. Rebaixando.")
                destino.unlink()
        elif local_size > expected_size:
            print(f"  [CORROMPIDO] Tamanho maior que esperado. Rebaixando.")
            destino.unlink()
        else:
            print(f"  [RETOMAR] {nome} "
                  f"({local_size/1024**2:.0f} MB de "
                  f"{expected_size/1024**2:.0f} MB)")

    existente = destino.stat().st_size if destino.exists() else 0
    headers = dict(UA)
    if existente > 0:
        headers["Range"] = f"bytes={existente}-"

    print(f"  Baixando: {url}")
    print(f"  Destino: {destino} "
          f"(~{expected_size/1024**3:.2f} GB)")

    inicio = time.time()
    try:
        with requests.get(url, headers=headers, stream=True,
                         timeout=TIMEOUT, allow_redirects=True) as r:
            r.raise_for_status()
            modo = "ab" if existente > 0 else "wb"
            with open(destino, modo) as f:
                baixado = existente
                ultimo_print = baixado
                for chunk in r.iter_content(chunk_size=CHUNK):
                    if chunk:
                        f.write(chunk)
                        baixado += len(chunk)
                        if baixado - ultimo_print >= 200 * 1024**2:
                            pct = baixado / expected_size * 100
                            print(f"\r    {baixado/1024**2:.0f} MB / "
                                  f"{expected_size/1024**2:.0f} MB "
                                  f"({pct:.1f}%)", end="", flush=True)
                            ultimo_print = baixado
        print()
    except Exception as e:
        print(f"\n  [ERRO download] {e}")
        return False

    # Verificacao final
    final = destino.stat().st_size
    if final != expected_size:
        print(f"  [ERRO] Tamanho final {final/1024**2:.0f} MB "
              f"!= esperado {expected_size/1024**2:.0f} MB")
        return False

    print(f"  [VERIFICAR MD5]...")
    if not verify_md5(destino, expected_md5):
        print(f"  [ERRO] MD5 nao confere!")
        return False

    dur = time.time() - inicio
    print(f"  [OK] {nome} ({final/1024**2:.0f} MB em {dur:.0f}s, MD5 OK)")
    return True

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true",
                   help="Verifica URLs e tamanhos na API, sem baixar")
    p.add_argument("--list", action="store_true",
                   help="Lista arquivos esperados (metadata local)")
    p.add_argument("--verify-only", action="store_true",
                   help="Verifica MD5 dos arquivos ja baixados")
    p.add_argument("--all", action="store_true",
                   help="Baixa os 6 indicadores usados (sem u2)")
    p.add_argument("--indicators", type=str, default="",
                   help="Lista separada por virgula (ex: Tmax,Tmin,pr)")
    args = p.parse_args()

    sep("BR-DWGD ZENODO v2 - DOWNLOAD")

    # Consulta API
    meta = fetch_zenodo_metadata()

    if args.list:
        print(f"  Registro: https://zenodo.org/records/{ZENODO_RECORD}")
        print(f"  Cobertura: 1961-01-01 a 2024-03-20")
        print(f"  Destino: {OUT_DIR}")
        print(f"\n  {'Indicador':<10} {'Arquivo':<25}")
        print(f"  {'-'*10} {'-'*25}")
        for k, nome in ARQUIVOS.items():
            print(f"  {k:<10} {nome:<25}")
        return

    if args.check:
        if meta is None:
            print("  [ERRO] Sem acesso a API do Zenodo.")
            sys.exit(1)
        print(f"  {'Ind':<6} {'Arquivo':<25} {'Tamanho':>12} {'MD5':>10} {'Status':>8}")
        print(f"  {'-'*6} {'-'*25} {'-'*12} {'-'*10} {'-'*8}")
        ok = 0
        for k, nome in ARQUIVOS.items():
            if nome in meta:
                m = meta[nome]
                size_mb = m["size"] / 1024**2
                md5 = m["checksum"][:10] if m["checksum"] else "-"
                print(f"  {k:<6} {nome:<25} {size_mb:>10.0f} MB "
                      f"{md5:>10} {'OK':>8}")
                ok += 1
            else:
                print(f"  {k:<6} {nome:<25} {'-':>12} {'-':>10} {'MISSING':>8}")
        print(f"\n  {ok}/{len(ARQUIVOS)} arquivos confirmados no Zenodo.")
        return

    if args.verify_only:
        if meta is None:
            print("  [ERRO] Sem acesso a API do Zenodo.")
            sys.exit(1)
        total = 0
        ok = 0
        for k, nome in ARQUIVOS.items():
            destino = OUT_DIR / nome
            if not destino.exists():
                continue
            total += 1
            print(f"  {nome}: ", end="")
            if nome in meta and verify_md5(destino, meta[nome]["checksum"]):
                print("OK")
                ok += 1
            else:
                print("FALHA")
        print(f"\n  {ok}/{total} arquivos verificados.")
        return

    if args.all:
        selecao = INDICADORES_PADRAO
    elif args.indicators:
        selecao = [x.strip() for x in args.indicators.split(",")]
        invalidos = [x for x in selecao if x not in ARQUIVOS]
        if invalidos:
            print(f"  [ERRO] Invalidos: {invalidos}")
            print(f"  Validos: {list(ARQUIVOS.keys())}")
            sys.exit(1)
    else:
        print("  [ERRO] Especifique --indicators, --all, --check ou --list.")
        sys.exit(1)

    if meta is None:
        print("  [AVISO] API indisponivel. Nao e possivel baixar com seguranca.")
        sys.exit(1)

    # Valida selecao
    faltando = [k for k in selecao
                if ARQUIVOS[k] not in meta]
    if faltando:
        print(f"  [ERRO] Nao estao no Zenodo: {faltando}")
        sys.exit(1)

    # Info de tamanho
    total_bytes = sum(meta[ARQUIVOS[k]]["size"] for k in selecao)
    print(f"  Selecionados: {selecao}")
    print(f"  Tamanho total: {total_bytes/1024**3:.2f} GB")
    print(f"  Destino: {OUT_DIR}")

    import shutil
    livre_gb = shutil.disk_usage(OUT_DIR).free / (1024**3)
    print(f"  Espaco livre: {livre_gb:.1f} GB")
    if livre_gb < total_bytes / 1024**3 * 1.1:
        print(f"  [AVISO] Espaco pode ser insuficiente.")

    ok = 0
    for k in selecao:
        nome = ARQUIVOS[k]
        sep(f"Baixando {k}: {nome}")
        if baixar_arquivo(nome, meta[nome]):
            ok += 1

    sep("RESUMO")
    print(f"  Baixados: {ok}/{len(selecao)}")
    print(f"  Pasta: {OUT_DIR}")
    if ok == len(selecao):
        print("\n  [OK] Todos baixados e verificados.")
    else:
        print("\n  [AVISO] Rode de novo para retomar.")

if __name__ == "__main__":
    main()