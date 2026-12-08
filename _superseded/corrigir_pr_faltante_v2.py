"""
Corrige os municípios com pr 100% NaN.
Preenche APENAS a coluna pr com valores do vizinho, preservando os demais indicadores.
"""

import gc
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]  # was data root; now use dengue_panel.paths

ARQ_DIARIO = BASE_DIR / 'raw/climate' / 'parquets' / 'dados_clima_brdwgd_diario.parquet'
BACKUP = ARQ_DIARIO.with_suffix(".parquet.bak2")

pd.set_option("display.width", 200)

def identificar_municipios_sem_pr(df):
    prop_nan = df.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    return sorted(prop_nan[prop_nan == 1.0].index.tolist())

def encontrar_vizinho(df, cod_faltante, municipios_faltantes):
    """Vizinho mais próximo na mesma UF (por proximidade numérica do código IBGE)."""
    uf = cod_faltante[:2]
    candidatos = df[(df["cod_mun"].str.startswith(uf)) &
                    (~df["cod_mun"].isin(municipios_faltantes))]
    if len(candidatos) == 0:
        return None
    muns_uf = candidatos["cod_mun"].unique()
    difs = np.abs(muns_uf.astype(int) - int(cod_faltante))
    return muns_uf[np.argmin(difs)]

def main():
    print("Restaurando do backup .bak2 (estado original, antes da imputação errada)...")
    if not BACKUP.exists():
        print(f"✗ Backup {BACKUP.name} não encontrado.")
        return

    df = pd.read_parquet(BACKUP)
    df["date"] = pd.to_datetime(df["date"])
    print(f"  {len(df):,} registros | {df['cod_mun'].nunique()} municípios")

    # Identifica faltantes
    print("\nIdentificando municípios com pr 100% NaN...")
    faltantes = identificar_municipios_sem_pr(df)
    print(f"  Encontrados: {len(faltantes)}")

    # Para cada faltante, preenche SOMENTE pr
    print("\nPreenchendo apenas a coluna pr (demais colunas intactas)...")
    df = df.set_index(["cod_mun", "date"]).sort_index()

    for cod in faltantes:
        vizinho = encontrar_vizinho(df.reset_index(), cod, faltantes)
        if vizinho is None:
            print(f"  ⚠ {cod}: nenhum vizinho encontrado")
            continue

        # Pega série de pr do vizinho indexada por data
        pr_vizinho = (
            df.loc[vizinho, "pr"]
            .rename("pr_novo")
        )

        # Aplica ao município faltante, alinhando por data
        try:
            df.loc[cod, "pr"] = pr_vizinho.reindex(df.loc[cod].index).values
            print(f"  ✓ {cod} ← {vizinho}")
        except Exception as e:
            print(f"  ✗ {cod}: {e}")

    df = df.reset_index().sort_values(["cod_mun", "date"]).reset_index(drop=True)

    # Validação
    print(f"\n=== VALIDAÇÃO FINAL ===")
    print(f"Registros totais: {len(df):,}")
    print(f"Municípios únicos: {df['cod_mun'].nunique()}")

    prop_nan_pr = df.groupby("cod_mun")["pr"].apply(lambda x: x.isna().mean())
    print(f"Municípios com pr 100% NaN: {(prop_nan_pr == 1.0).sum()}")
    print(f"Municípios com pr > 0% NaN: {(prop_nan_pr > 0).sum()}")

    # Verifica outros indicadores (não podem ter piorado)
    for col in ["tmax", "tmin", "rh", "eto", "rs"]:
        n_nan = df[col].isna().sum()
        print(f"  {col}: {n_nan:,} NaN ({n_nan/len(df)*100:.3f}%)")

    # Amostra 1100015
    print("\n1100015 em jan/2000 (após correção):")
    sub = df[(df["cod_mun"] == "1100015") &
             (df["date"] >= "2000-01-01") &
             (df["date"] <= "2000-01-07")]
    print(sub[["date", "tmax", "tmin", "pr", "rh", "eto", "rs"]].to_string(index=False))

    # Salva
    print(f"\nSalvando em {ARQ_DIARIO.name} ...")
    df.to_parquet(ARQ_DIARIO, index=False, compression="snappy")
    print(f"  ✓ {len(df):,} registros")
    print(f"  Tamanho: {ARQ_DIARIO.stat().st_size / 1024**2:.1f} MB")

if __name__ == "__main__":
    main()