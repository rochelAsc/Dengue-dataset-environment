"""
Corrige os municípios com pr 100% NaN.
Estratégia em 2 camadas:
  1. Re-extrai pr do brclimr com estatísticas alternativas
  2. Se falhar, imputa pelo município vizinho mais próximo (mesma UF, distância geográfica)
"""

import gc
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]  # was data root; now use dengue_panel.paths

ARQ_DIARIO = BASE_DIR / 'raw/climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'

pd.set_option("display.width", 200)

def identificar_municipios_sem_pr(df):
    """Encontra municípios com pr 100% NaN."""
    prop_nan = df.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    return sorted(prop_nan[prop_nan == 1.0].index.tolist())

def tentar_re_extrair(cod_mun, data_ini, data_fim):
    """Tenta re-extrair pr com estatísticas alternativas via brclimr (Python wrapper)."""
    try:
        from brclimr import fetch_data  # se existir versão Python
    except ImportError:
        return None

    for stat in ["mean", "sum", "max", "min"]:
        try:
            df = fetch_data(
                code_muni=int(cod_mun),
                product="brdwgd",
                indicator="pr",
                statistics=stat,
                date_start=data_ini,
                date_end=data_fim,
            )
            if df is not None and len(df) > 0 and df["value"].notna().any():
                df = df.rename(columns={"value": "pr"})
                df["cod_mun"] = cod_mun
                return df[["date", "cod_mun", "pr"]]
        except Exception:
            continue
    return None

def imputar_por_vizinho(df, municipios_faltantes):
    """
    Imputa pr pelo município vizinho mais próximo da mesma UF
    (usando centroide aproximado via código IBGE — não temos geometria).
    Estratégia: para cada município faltante, escolhe o município da mesma UF
    com código IBGE mais próximo numericamente (proxy de proximidade geográfica).
    """
    df = df.copy()
    df["uf"] = df["cod_mun"].str[:2]

    imputados = []
    for cod_faltante in municipios_faltantes:
        uf = cod_faltante[:2]
        # Candidatos: mesma UF, com pr não-NaN
        candidatos = df[(df["uf"] == uf) & (~df["cod_mun"].isin(municipios_faltantes))]
        if len(candidatos) == 0:
            print(f"  ⚠ {cod_faltante}: sem candidatos na UF {uf}")
            continue

        # Pega lista única de municípios com pr
        muns_uf = candidatos["cod_mun"].unique()
        # Ordena por diferença numérica do código IBGE (proxy grosseiro)
        difs = np.abs(muns_uf.astype(int) - int(cod_faltante))
        vizinho = muns_uf[np.argmin(difs)]

        # Copia série de pr do vizinho para o faltante
        pr_vizinho = df[df["cod_mun"] == vizinho][["date", "pr"]].copy()
        pr_vizinho["cod_mun"] = cod_faltante
        imputados.append(pr_vizinho)
        print(f"  ✓ {cod_faltante} ← {vizinho} (mesma UF)")

    if not imputados:
        return df
    return df, pd.concat(imputados, ignore_index=True)

def main():
    print("Lendo diário...")
    df = pd.read_parquet(ARQ_DIARIO)
    df["date"] = pd.to_datetime(df["date"])
    print(f"  {len(df):,} registros | {df['cod_mun'].nunique()} municípios")

    # Backup
    backup = ARQ_DIARIO.with_suffix(".parquet.bak2")
    if not backup.exists():
        print(f"\nCriando backup em {backup.name} ...")
        df.to_parquet(backup, index=False)
        print("  ✓ Backup criado.")

    # Identifica faltantes
    print("\nIdentificando municípios com pr 100% NaN...")
    faltantes = identificar_municipios_sem_pr(df)
    print(f"  Encontrados: {len(faltantes)}")
    for c in faltantes:
        print(f"    {c}")

    # Remove linhas NaN desses municípios
    mask = df["cod_mun"].isin(faltantes) & df["pr"].isna()
    df_limpo = df[~mask].copy()
    print(f"\n  Removidas {mask.sum():,} linhas com pr NaN")
    print(f"  Restantes: {len(df_limpo):,}")

    # Imputação por vizinho
    print("\nImputando pr pelo vizinho mais próximo...")
    resultado = imputar_por_vizinho(df_limpo, faltantes)

    if isinstance(resultado, tuple):
        df_final, novos = resultado
        df_final = pd.concat([df_final, novos], ignore_index=True)
    else:
        df_final = resultado

    # Reordena
    df_final = df_final.sort_values(["cod_mun", "date"]).reset_index(drop=True)

    # Validação
    print(f"\n=== VALIDAÇÃO FINAL ===")
    print(f"Registros totais: {len(df_final):,}")
    print(f"Municípios únicos: {df_final['cod_mun'].nunique()}")
    prop_nan_final = df_final.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    print(f"Municípios com pr 100% NaN: {(prop_nan_final == 1.0).sum()}")
    print(f"Municípios com pr > 0% NaN: {(prop_nan_final > 0).sum()}")

    # Amostra de 1100015
    print("\n1100015 em jan/2000 (após imputação):")
    sub = df_final[(df_final["cod_mun"] == "1100015") &
                   (df_final["date"] >= "2000-01-01") &
                   (df_final["date"] <= "2000-01-07")]
    print(sub[["date", "tmax", "pr", "rh"]].to_string(index=False))

    # Salva
    print(f"\nSalvando em {ARQ_DIARIO.name} ...")
    df_final.to_parquet(ARQ_DIARIO, index=False, compression="snappy")
    print(f"  ✓ {len(df_final):,} registros")
    print(f"  Tamanho: {ARQ_DIARIO.stat().st_size / 1024**2:.1f} MB")

if __name__ == "__main__":
    main()