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
Preenche os 6 municípios faltantes no dataset climático com o clima
do município-mãe (do qual foram desmembrados).
"""

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import gc

ARQ_CLIMA = BASE_DIR / 'raw' / 'climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'
ARQ_SAIDA = ARQ_CLIMA  # sobrescreve após backup

# Mapeamento: filho → mãe
MAPA_FILHO_MAE = {
    "1504752": "1506807",  # Mojuí dos Campos  → Santarém
    "4212650": "4209409",  # Pescaria Brava   → Laguna
    "4220000": "4207007",  # Balneário Rincão → Içara
    "4314548": "4302105",  # Pinto Bandeira   → Bento Gonçalves
    "5006275": "5003256",  # Paraíso das Águas → Costa Rica
    "5101837": "5107925",  # Boa Esperança do Norte → Sorriso
}

def main():
    print(f"Lendo clima consolidado: {ARQ_CLIMA.name}")
    clima = pd.read_parquet(ARQ_CLIMA)
    print(f"  Registros: {len(clima):,}")
    print(f"  Municípios: {clima['cod_mun'].nunique():,}")

    # Backup
    backup = ARQ_CLIMA.with_suffix(".parquet.bak")
    if not backup.exists():
        print(f"\nCriando backup em {backup.name} ...")
        clima.to_parquet(backup, index=False)
        print("  ✓ Backup criado.")

    # Para cada filho, replica as linhas da mãe
    replicas = []
    for filho, mae in MAPA_FILHO_MAE.items():
        linhas_mae = clima[clima["cod_mun"] == mae].copy()
        if linhas_mae.empty:
            print(f"  ⚠ Mãe {mae} não encontrada para filho {filho}")
            continue
        linhas_mae["cod_mun"] = filho
        replicas.append(linhas_mae)
        print(f"  ✓ {filho} ← {mae} ({len(linhas_mae):,} linhas replicadas)")

    if not replicas:
        print("Nada a fazer.")
        return

    # Concatena
    replicas_df = pd.concat(replicas, ignore_index=True)
    print(f"\nTotal de linhas adicionadas: {len(replicas_df):,}")

    # Junta com o original
    clima_final = pd.concat([clima, replicas_df], ignore_index=True)
    del clima, replicas, replicas_df
    gc.collect()

    # Ordena por cod_mun, date (facilita leituras futuras com filtro)
    clima_final = clima_final.sort_values(["cod_mun", "date"]).reset_index(drop=True)
    print(f"Total final: {len(clima_final):,} registros")
    print(f"Municípios: {clima_final['cod_mun'].nunique():,}")

    # Salva
    print(f"\nSalvando em {ARQ_SAIDA.name} ...")
    clima_final.to_parquet(ARQ_SAIDA, index=False, compression="snappy")
    print("  ✓ Concluído.")

    # Verificação final
    print("\n=== VERIFICAÇÃO ===")
    faltantes_apos = set(MAPA_FILHO_MAE.keys()) - set(clima_final["cod_mun"].unique())
    if faltantes_apos:
        print(f"⚠ Ainda faltam: {faltantes_apos}")
    else:
        print("✓ Todos os 6 municípios foram preenchidos.")

if __name__ == "__main__":
    main()