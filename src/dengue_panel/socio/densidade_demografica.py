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

import requests
import pandas as pd
DIR_SOCIO = BASE_DIR / 'raw' / 'socio'
DIR_POP = BASE_DIR / 'raw' / 'population' / 'dados_populacao_parquet'
ARQ_SAIDA = DIR_SOCIO / "densidade_demografica.parquet"

print("Baixando área territorial (Tabela 1301, SIDRA)...")
url = "https://apisidra.ibge.gov.br/values/t/1301/n6/all/v/615/p/2010"
resp = requests.get(url, timeout=180)
resp.raise_for_status()
linhas = resp.json()

df_raw = pd.DataFrame(linhas[1:])
print(f"  Linhas: {len(df_raw):,}")
print(f"  Tipos: {df_raw[['D1C', 'V']].dtypes.to_dict()}")
print(f"  Amostra (valores brutos):\n{df_raw[['D1C', 'V']].head(5).to_string(index=False)}")

def limpar_numero(v):
    if v is None or v in ("...", "-", "..", "X", ""):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if "," in s and "." in s:
        return float(s.replace(".", "").replace(",", "."))
    if "," in s:
        return float(s.replace(",", "."))
    return float(s)

areas = df_raw[["D1C", "V"]].rename(columns={"D1C": "cod_mun", "V": "area_km2"}).copy()
areas["cod_mun"] = areas["cod_mun"].astype(str).str.zfill(7)
areas["area_km2"] = areas["area_km2"].apply(limpar_numero)
areas = areas.dropna(subset=["area_km2"])
print(f"  {len(areas):,} municípios com área válida")

# Diagnóstico com municípios conhecidos
checks = {
    "3550308": ("São Paulo/SP", 1521),
    "1500602": ("Altamira/PA", 159533),
    "1100015": ("Alta Floresta D'Oeste/RO", 7067),
    "3304557": ("Rio de Janeiro/RJ", 1200),
}
print("\nDiagnóstico de áreas (esperado vs obtido):")
areas_idx = areas.set_index("cod_mun")["area_km2"]
for cod, (nome, esperado) in checks.items():
    if cod in areas_idx.index:
        obtido = areas_idx[cod]
        ratio = obtido / esperado
        status = "✓" if 0.95 < ratio < 1.05 else "⚠"
        print(f"  {status} {nome}: {obtido:.1f} (esperado {esperado}, ratio {ratio:.2f})")

# População
print("\nLendo população...")
pop = pd.read_parquet(DIR_POP / "pop_mun_ano.parquet")
pop["cod_mun"] = pop["cod_mun"].astype(str).str.zfill(7)

# Merge e cálculo
print("Calculando densidade demográfica...")
dens = pop.merge(areas, on="cod_mun", how="left")
dens["densidade_hab_km2"] = dens["populacao_total"] / dens["area_km2"]
dens = dens[["cod_mun", "ano", "area_km2", "densidade_hab_km2"]]
dens = dens.sort_values(["cod_mun", "ano"]).reset_index(drop=True)

print(f"\n✓ Shape final: {dens.shape}")
print(f"  Municípios: {dens['cod_mun'].nunique():,}")
print(f"  Área (km²): min={dens['area_km2'].min():.2f}, "
      f"mediana={dens['area_km2'].median():.2f}, "
      f"max={dens['area_km2'].max():.2f}")
print(f"  Densidade (hab/km²): min={dens['densidade_hab_km2'].min():.2f}, "
      f"mediana={dens['densidade_hab_km2'].median():.2f}, "
      f"max={dens['densidade_hab_km2'].max():.2f}")

dens.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
print(f"\n✓ Salvo em: {ARQ_SAIDA}")