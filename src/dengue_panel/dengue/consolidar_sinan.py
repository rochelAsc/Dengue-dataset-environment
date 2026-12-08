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
Consolida os 26 Parquets harmonizados em um único arquivo.
Faz unificação EXPLÍCITA de schema para não perder colunas.
"""

import gc
import pyarrow as pa
import pyarrow.parquet as pq
DIR_HARM = RAW_DENGUE / "dados_sinan_harmonizado"
ARQUIVO_CONSOLIDADO = RAW_DENGUE / "sinan_dengue_2000_2025_harmonizado.parquet"

BATCH_SIZE = 100_000

def unificar_schemas(arquivos):
    """Lê todos os schemas e retorna a união de colunas com tipos coerentes."""
    schemas = []
    for f in arquivos:
        schemas.append(pq.read_schema(f))

    print(f"Lendo {len(schemas)} schemas individuais...")

    # unify_schemas faz a união, promovendo tipos quando necessário
    schema_unificado = pa.unify_schemas(schemas)
    print(f"Schema unificado: {len(schema_unificado.names)} colunas")
    return schema_unificado

def ajustar_tabela(tabela, schema_alvo):
    """Adiciona colunas faltantes como null e reordena para bater com o schema."""
    colunas_atuais = set(tabela.column_names)
    colunas_alvo = set(schema_alvo.names)

    # Adiciona colunas ausentes como null
    for nome in schema_alvo.names:
        if nome not in colunas_atuais:
            campo = schema_alvo.field(nome)
            nulls = pa.nulls(tabela.num_rows, type=campo.type)
            tabela = tabela.append_column(nome, nulls)

    # Remove colunas extras (não deveria haver, mas por segurança)
    for nome in list(tabela.column_names):
        if nome not in colunas_alvo:
            idx = tabela.column_names.index(nome)
            tabela = tabela.remove_column(idx)

    # Reordena para bater com o schema alvo
    tabela = tabela.select(schema_alvo.names)

    # Faz cast final para os tipos exatos do schema unificado
    tabela = tabela.cast(schema_alvo)
    return tabela

def main():
    if ARQUIVO_CONSOLIDADO.exists():
        print(f"⚠ {ARQUIVO_CONSOLIDADO.name} já existe.")
        resposta = input("Apagar e regenerar? [s/N]: ").strip().lower()
        if resposta != "s":
            print("Cancelado.")
            return
        ARQUIVO_CONSOLIDADO.unlink()

    arquivos = sorted(DIR_HARM.glob("*.parquet"))
    print(f"Arquivos encontrados: {len(arquivos)}\n")

    # 1. Unifica schema explicitamente
    schema_unificado = unificar_schemas(arquivos)

    # 2. Estatísticas antes de escrever
    print(f"\nTotal de registros estimado: ", end="", flush=True)
    total_est = sum(pq.read_metadata(f).num_rows for f in arquivos)
    print(f"{total_est:,}")
    print(f"Total de colunas: {len(schema_unificado.names)}")
    print(f"\nEscrevendo consolidado em {ARQUIVO_CONSOLIDADO.name} ...")

    writer = None
    total = 0
    n_batches = 0

    try:
        for caminho in arquivos:
            pf = pq.ParquetFile(caminho)
            for batch in pf.iter_batches(batch_size=BATCH_SIZE):
                tabela = pa.Table.from_batches([batch])
                tabela = ajustar_tabela(tabela, schema_unificado)

                if writer is None:
                    writer = pq.ParquetWriter(
                        ARQUIVO_CONSOLIDADO,
                        schema_unificado,
                        compression="snappy",
                    )
                writer.write_table(tabela)
                total += tabela.num_rows
                n_batches += 1

                if n_batches % 20 == 0:
                    print(f"  ... {total:,} registros ({n_batches} batches)")
                    gc.collect()

                del tabela, batch
                gc.collect()

        if writer is not None:
            writer.close()

        meta = pq.read_metadata(ARQUIVO_CONSOLIDADO)
        print(f"\n✓ Consolidado criado:")
        print(f"  Registros : {meta.num_rows:,}")
        print(f"  Colunas   : {meta.num_columns}")
        print(f"  Row groups: {meta.num_row_groups}")
        print(f"  Tamanho   : {ARQUIVO_CONSOLIDADO.stat().st_size / (1024**3):.2f} GB")
        print(f"  Caminho   : {ARQUIVO_CONSOLIDADO.resolve()}")

    except KeyboardInterrupt:
        print("\n⚠ Interrompido pelo usuário.")
        if writer is not None:
            writer.close()
        if ARQUIVO_CONSOLIDADO.exists():
            ARQUIVO_CONSOLIDADO.unlink()
            print("Arquivo parcial removido.")
    except Exception as e:
        print(f"\n✗ Falha: {type(e).__name__} — {e}")
        import traceback
        traceback.print_exc()
        if writer is not None:
            writer.close()
        if ARQUIVO_CONSOLIDADO.exists():
            ARQUIVO_CONSOLIDADO.unlink()

if __name__ == "__main__":
    main()