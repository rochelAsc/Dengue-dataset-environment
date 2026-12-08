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
Converte cada .dbf em Parquet individual, processando em chunks.
Força todas as colunas para string para garantir schema consistente.
"""

import gc
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from dbfread import DBF

DIR_DBF = RAW_DENGUE / "dados_sinan_dbf"
DIR_PARQUET = RAW_DENGUE / "dados_sinan_parquet"
DIR_PARQUET.mkdir(exist_ok=True)

CHUNK_SIZE = 50_000

def ler_dbf_em_chunks(caminho_dbf, chunk_size=CHUNK_SIZE):
    """Lê um DBF em chunks. raw=False decodifica strings automaticamente."""
    tabela = DBF(
        str(caminho_dbf),
        encoding="iso-8859-1",
        load=False,
        ignore_missing_memofile=True,
    )
    buffer = []
    for record in tabela:
        buffer.append(record)
        if len(buffer) >= chunk_size:
            yield pd.DataFrame(buffer)
            buffer = []
    if buffer:
        yield pd.DataFrame(buffer)

def criar_schema(caminho_dbf, ano):
    """Cria schema Arrow fixo: todas as colunas como string + ano_arquivo."""
    t = DBF(str(caminho_dbf), encoding="iso-8859-1", load=False)
    campos = [(name, pa.string()) for name in t.field_names]
    campos.append(("ano_arquivo", pa.int32()))
    return pa.schema(campos)

def normalizar_chunk(df, ano):
    """Força todas as colunas para string em uma única operação (sem fragmentação)."""
    df = df.fillna("").astype(str)
    df["ano_arquivo"] = pd.array([ano] * len(df), dtype="int32")
    return df

def main():
    arquivos = sorted(DIR_DBF.glob("DENGBR*.dbf"))
    print(f"Encontrados {len(arquivos)} arquivos .dbf.\n")

    for caminho in arquivos:
        ano = 2000 + int(caminho.stem[-2:])
        saida = DIR_PARQUET / f"sinan_dengue_{ano}.parquet"

        if saida.exists():
            print(f"✓ {saida.name} já existe, pulando.")
            continue

        print(f"→ Processando {caminho.name} (ano {ano}) ...")

        try:
            schema = criar_schema(caminho, ano)
            writer = pq.ParquetWriter(saida, schema, compression="snappy")
            total = 0

            for chunk in ler_dbf_em_chunks(caminho):
                chunk = normalizar_chunk(chunk, ano)
                tabela = pa.Table.from_pandas(
                    chunk, schema=schema, preserve_index=False
                )
                writer.write_table(tabela)
                total += len(chunk)
                del chunk, tabela
                gc.collect()

            writer.close()
            print(f"    ✓ {total:,} registros salvos em {saida.name}")
        except Exception as e:
            print(f"    ✗ Falha: {type(e).__name__} — {e}")
            try:
                if writer is not None:
                    writer.close()
            except Exception:
                pass

        gc.collect()

    print("\nConcluído.")

if __name__ == "__main__":
    main()