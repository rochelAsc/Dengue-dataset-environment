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
Harmonização dos microdados SINAN Dengue (2000-2025).
Mantém TODAS as colunas originais (lowercase) + adiciona colunas padronizadas.
Processa em chunks via ParquetFile.iter_batches para controlar RAM.
"""

import gc
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
DIR_PARQUET = RAW_DENGUE / "dados_sinan_parquet"
DIR_HARM = RAW_DENGUE / "dados_sinan_harmonizado"
DIR_HARM.mkdir(exist_ok=True)

CHUNK_SIZE = 200_000

# ─── Mapeamentos ───────────────────────────────────────────────
MAPA_SEXO = {
    "M": "Masculino", "F": "Feminino",
    "1": "Masculino", "2": "Feminino",
    "I": "Ignorado", "0": "Ignorado", "9": "Ignorado",
}

MAPA_RACA = {
    "1": "Branca", "2": "Preta", "3": "Amarela",
    "4": "Parda", "5": "Indigena",
    "0": "Ignorado", "9": "Ignorado",
}

# ─── Helper crítico: conversão segura para Int32 nullable ──────
def para_int32_nullable(serie):
    """
    Converte série para Int32 nullable SEM falhar com NaN.
    Estratégia: preenche NaN temporariamente com 0, faz cast, e reaplica máscara.
    """
    numerico = pd.to_numeric(serie, errors="coerce")
    na_mask = numerico.isna()
    # Arredonda para garantir inteiros, preenche NaN com 0 temporariamente
    resultado = numerico.fillna(0).round().astype("int64").astype("Int32")
    # Reaplica a máscara de NaN
    resultado = resultado.mask(na_mask)
    return resultado

def get_col(df, *nomes):
    for n in nomes:
        if n in df.columns:
            return df[n]
    return pd.Series([None] * len(df), index=df.index, dtype=object)

def parse_data(df, *nomes):
    serie = get_col(df, *nomes)
    return pd.to_datetime(serie, format="%Y%m%d", errors="coerce")

def calcular_idade_anos(df):
    """NU_IDADE (grupo 1) ou NU_IDADE_N (grupos 2-3)."""
    if "nu_idade" in df.columns and "nu_idade_n" not in df.columns:
        return para_int32_nullable(df["nu_idade"])

    if "nu_idade_n" in df.columns:
        codigo = pd.to_numeric(df["nu_idade_n"], errors="coerce")
        unidade = (codigo // 1000).fillna(-1)
        valor = (codigo % 1000).fillna(0)
        idade = pd.Series(np.nan, index=df.index, dtype="float64")
        idade[unidade == 4] = valor[unidade == 4]              # anos
        idade[unidade == 3] = valor[unidade == 3] // 12         # meses -> anos
        idade[unidade.isin([1, 2])] = 0                         # horas/dias -> 0
        return para_int32_nullable(idade)

    return pd.array([pd.NA] * len(df), dtype="Int32")

def classificar_faixa_etaria(idade):
    """Classifica idade (anos) em faixas etárias, sem pd.cut."""
    # Converte para numpy int64 com -1 como sentinela
    if isinstance(idade, pd.Series):
        arr = idade.to_numpy(dtype="float64", na_value=np.nan)
    else:
        arr = pd.Series(idade).to_numpy(dtype="float64", na_value=np.nan)
    arr_int = np.where(np.isnan(arr), -1, np.round(arr)).astype("int64")

    condicoes = [
        arr_int < 0,
        arr_int == 0,
        (arr_int >= 1) & (arr_int <= 4),
        (arr_int >= 5) & (arr_int <= 9),
        (arr_int >= 10) & (arr_int <= 14),
        (arr_int >= 15) & (arr_int <= 19),
        (arr_int >= 20) & (arr_int <= 29),
        (arr_int >= 30) & (arr_int <= 39),
        (arr_int >= 40) & (arr_int <= 49),
        (arr_int >= 50) & (arr_int <= 59),
        (arr_int >= 60) & (arr_int <= 69),
        (arr_int >= 70) & (arr_int <= 79),
        arr_int >= 80,
    ]
    valores = [
        "Ignorado", "<1", "1-4", "5-9", "10-14", "15-19",
        "20-29", "30-39", "40-49", "50-59",
        "60-69", "70-79", "80+",
    ]
    return pd.Series(
        np.select(condicoes, valores, default="Ignorado"),
        index=idade.index if isinstance(idade, pd.Series) else None,
        dtype="object",
    )

def classificar_final(serie):
    s = serie.astype(str).str.strip()
    resultado = pd.Series("Ignorado", index=s.index)
    resultado[s.isin(["10", "11", "12", "13"])] = "Confirmado"
    resultado[s == "5"] = "Descartado"
    return resultado

def classificar_criterio(serie):
    s = serie.astype(str).str.strip()
    resultado = pd.Series("Ignorado", index=s.index)
    resultado[s == "1"] = "Laboratorial"
    resultado[s == "2"] = "Clinico-epidemiologico"
    resultado[s == "3"] = "Em investigacao"
    return resultado

def classificar_evolucao(serie):
    s = serie.astype(str).str.strip()
    resultado = pd.Series("Ignorado", index=s.index)
    resultado[s == "1"] = "Cura"
    resultado[s == "2"] = "Obito por dengue"
    resultado[s == "3"] = "Obito por outras causas"
    resultado[s == "4"] = "Em investigacao"
    return resultado

def mapear_serie(serie, mapa, default="Ignorado"):
    """Mapeia série via dicionário. Usa factorize + lookup (mais rápido)."""
    s = serie.astype(str).str.strip().str.upper()
    codigos, unicos = pd.factorize(s, sort=False)
    # Aplica o mapa apenas nos valores únicos
    unicos_mapeados = pd.Series(unicos).map(mapa).fillna(default).to_numpy()
    resultado = unicos_mapeados[codigos]
    return pd.Series(resultado, index=serie.index, dtype="object")

# ─── Harmonização de um chunk ──────────────────────────────────
def harmonizar_chunk(df, ano):
    df.columns = [c.lower() for c in df.columns]

    # ── Código do município (7 dígitos) ──
    if "id_municip" in df.columns:
        cod = df["id_municip"].astype(str).str.strip()
        cod = cod.where(cod.str.len() > 0)
        df["cod_mun"] = cod.str.zfill(7)
    else:
        df["cod_mun"] = None

    # ── Ano e semana epidemiológica ──
    if "sem_not" in df.columns:
        sem = df["sem_not"].astype(str).str.strip()
        df["ano_epi"] = para_int32_nullable(sem.str[:4])
        df["sem_epi"] = para_int32_nullable(sem.str[4:6])
    else:
        df["ano_epi"] = pd.array([pd.NA] * len(df), dtype="Int32")
        df["sem_epi"] = pd.array([pd.NA] * len(df), dtype="Int32")

    # ── Datas padronizadas ──
    df["dt_notificacao"]  = parse_data(df, "dt_notific")
    df["dt_sintomas"]     = parse_data(df, "dt_sin_pri")
    df["dt_encerramento"] = parse_data(df, "dt_encerra", "con_dt_enc")
    df["dt_obito"]        = parse_data(df, "dt_obito", "con_dt_obi")
    df["dt_internacao"]   = parse_data(df, "dt_interna")
    df["dt_investigacao"] = parse_data(df, "dt_invest", "ant_dt_inv")

    # ── Sexo ──
    if "cs_sexo" in df.columns:
        df["sexo"] = mapear_serie(df["cs_sexo"], MAPA_SEXO)
    else:
        df["sexo"] = "Ignorado"

    # ── Raça ──
    if "cs_raca" in df.columns:
        df["raca"] = mapear_serie(df["cs_raca"], MAPA_RACA)
    else:
        df["raca"] = "Ignorado"

    # ── Idade ──
    df["idade_anos"] = calcular_idade_anos(df)
    df["faixa_etaria"] = classificar_faixa_etaria(df["idade_anos"])

    # ── Classificação final ──
    serie_classi = get_col(df, "classi_fin", "con_classi")
    df["classificacao_final"] = classificar_final(serie_classi)

    # ── Critério de confirmação ──
    serie_crit = get_col(df, "criterio", "con_criter")
    df["criterio_confirmacao"] = classificar_criterio(serie_crit)

    # ── Evolução ──
    serie_evo = get_col(df, "evolucao", "con_evoluc")
    df["evolucao_padrao"] = classificar_evolucao(serie_evo)

    # ── Derivadas booleanas ──
    df["confirmado"]   = df["classificacao_final"] == "Confirmado"
    df["descartado"]   = df["classificacao_final"] == "Descartado"
    df["obito_dengue"] = df["evolucao_padrao"] == "Obito por dengue"

    if "hospitaliz" in df.columns:
        df["hospitalizado"] = df["hospitaliz"].astype(str).str.strip() == "1"
    else:
        df["hospitalizado"] = False

    df["ano_arquivo"] = pd.array([ano] * len(df), dtype="Int32")
    return df

# ─── Pipeline principal ────────────────────────────────────────
def main():
    arquivos = sorted(DIR_PARQUET.glob("sinan_dengue_*.parquet"))
    print(f"Encontrados {len(arquivos)} arquivos Parquet.\n")

    for caminho in arquivos:
        ano = int(caminho.stem.split("_")[-1])
        saida = DIR_HARM / f"sinan_dengue_{ano}_harm.parquet"

        if saida.exists():
            print(f"✓ {saida.name} já existe, pulando.")
            continue

        print(f"→ Harmonizando {caminho.name} ...")
        writer = None
        total = 0
        n_cols = 0
        n_chunks = 0

        try:
            pf = pq.ParquetFile(caminho)
            for batch in pf.iter_batches(batch_size=CHUNK_SIZE):
                df = batch.to_pandas()
                df = harmonizar_chunk(df, ano)

                tabela = pa.Table.from_pandas(df, preserve_index=False)
                if writer is None:
                    writer = pq.ParquetWriter(saida, tabela.schema,
                                              compression="snappy")
                writer.write_table(tabela)
                total += len(df)
                n_cols = tabela.num_columns
                n_chunks += 1
                del df, tabela, batch
                gc.collect()

            if writer is not None:
                writer.close()
            print(f"    ✓ {total:,} registros, {n_cols} colunas ({n_chunks} chunks)")
        except Exception as e:
            print(f"    ✗ Falha: {type(e).__name__} — {e}")
            import traceback
            traceback.print_exc()
            try:
                if writer is not None:
                    writer.close()
            except Exception:
                pass
            # Remove arquivo parcial para não deixar lixo
            if saida.exists():
                try:
                    saida.unlink()
                except Exception:
                    pass

        gc.collect()

    print("\nConcluído.")

if __name__ == "__main__":
    main()