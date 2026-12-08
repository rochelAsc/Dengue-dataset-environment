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
diagnostico_dataset.py
======================
Diagnostico do dataset Dengue Brasil 2000-2025.
Report-only. Nenhum arquivo e alterado.

Uso (PowerShell):
    python diagnostico_dataset.py
    python diagnostico_dataset.py *> diag_output.txt
"""

import sys
import platform
import warnings

warnings.filterwarnings("ignore")

F = {
    "base":  BASE_DIR / "processed" / "base_analitica_dengue_2000_2025.parquet",
    "pib":   BASE_DIR / "raw/socio" / "pib_municipal_anual.parquet",
    "idhm":  BASE_DIR / "raw/socio" / "idhm_municipal.parquet",
    "gini":  BASE_DIR / "raw/socio" / "gini_municipal.parquet",
    "dens":  BASE_DIR / "raw/socio" / "densidade_demografica.parquet",
    "mun":   BASE_DIR / "raw/socio" / "municipio_uf_regiao.parquet",
    "pop":   BASE_DIR / "raw/population" / "dados_populacao_parquet" / "pop_mun_ano.parquet",
    "clima": BASE_DIR / "raw/climate" / "parquets" / "dados_clima_semanal.parquet",
    "sinan": BASE_DIR / "interim" / "sinan_semanal_agregado.parquet",
}

def sep(t):
    print("\n" + "=" * 78)
    print(t)
    print("=" * 78)

def sub(t):
    print("\n--- " + t + " ---")

# ---------- start ----------
print("DIAGNOSTICO DATASET DENGUE BRASIL 2000-2025")
print("Report-only. Nenhum arquivo sera alterado.")
print("Host: " + platform.node() + "  |  Python " + sys.version.split()[0])
print("Base: " + str(BASE))

# ---------- S1: ambiente ----------
sep("S1. AMBIENTE")
try:
    import duckdb
    import pyarrow
    import pandas
    print("  duckdb  " + duckdb.__version__)
    print("  pyarrow " + pyarrow.__version__)
    print("  pandas  " + pandas.__version__)
    con = duckdb.connect()
    try:
        con.sql("SET threads=4")
    except Exception:
        pass
except Exception as e:
    print("  [ERRO FATAL] " + str(e))
    sys.exit(1)

def show(sql, max_rows=100):
    try:
        con.sql(sql).show(max_rows=max_rows)
        return True
    except Exception as e:
        print("  [ERRO] " + str(e))
        return False

# ---------- S2: arquivos ----------
sep("S2. ARQUIVOS")
for name, p in F.items():
    if p.exists():
        mb = p.stat().st_size / (1024 * 1024)
        print("  [OK]   " + name.ljust(6) + " " + p.name + "  (" + f"{mb:.1f}" + " MB)")
    else:
        print("  [MISS] " + name.ljust(6) + " " + str(p))

# ---------- S3: schemas ----------
sep("S3. SCHEMAS (nomes de colunas)")
import pyarrow.parquet as pq
for name, p in F.items():
    if not p.exists():
        continue
    sub(name + "  (" + p.name + ")")
    try:
        cols = pq.read_schema(p).names
        print("  " + str(len(cols)) + " colunas:")
        for c in cols:
            print("    - " + c)
    except Exception as e:
        print("  [ERRO] " + str(e))

# ---------- S4: base final cobertura ----------
if "base" in F and F["base"].exists():
    b = F["base"].as_posix()
    sep("S4. BASE FINAL - COBERTURA POR ANO_EPI")
    show(f"""
    SELECT ano_epi,
           count(*)                    AS linhas,
           count(DISTINCT cod_mun)     AS muns,
           count(DISTINCT sem_epi)     AS n_sem,
           min(sem_epi)                AS sem_min,
           max(sem_epi)                AS sem_max,
           sum(CASE WHEN populacao_total IS NOT NULL THEN 1 ELSE 0 END) AS pop_ok,
           sum(CASE WHEN pib_mil_reais   IS NOT NULL THEN 1 ELSE 0 END) AS pib_ok,
           sum(CASE WHEN idhm            IS NOT NULL THEN 1 ELSE 0 END) AS idhm_ok,
           sum(CASE WHEN gini            IS NOT NULL THEN 1 ELSE 0 END) AS gini_ok,
           sum(CASE WHEN pr_sum          IS NOT NULL THEN 1 ELSE 0 END) AS pr_ok,
           sum(CASE WHEN eto_sum         IS NOT NULL THEN 1 ELSE 0 END) AS eto_ok,
           sum(casos_confirmados)      AS casos
    FROM read_parquet('{b}')
    GROUP BY ano_epi ORDER BY ano_epi
    """)

    sep("S4b. PERIODO TOTAL COBERTO")
    show(f"""
    SELECT min(ano_epi) AS ano_min, max(ano_epi) AS ano_max,
           min(sem_epi) AS sem_min, max(sem_epi) AS sem_max,
           count(*) AS total_linhas
    FROM read_parquet('{b}')
    """)

# ---------- S5: PIB ----------
if "pib" in F and F["pib"].exists():
    p = F["pib"].as_posix()
    sep("S5. PIB MUNICIPAL - ESTRUTURA E COBERTURA")
    sub("sample (3 linhas)")
    show(f"SELECT * FROM read_parquet('{p}') LIMIT 3", max_rows=5)

    cols = pq.read_schema(F["pib"]).names
    ano_col = "ano" if "ano" in cols else ("ano_epi" if "ano_epi" in cols else None)

    if ano_col:
        sub("cobertura por ano")
        show(f"""
        SELECT {ano_col} AS ano, count(*) AS linhas,
               count(DISTINCT cod_mun) AS muns
        FROM read_parquet('{p}')
        GROUP BY {ano_col} ORDER BY {ano_col}
        """)

        sub("profundidade por municipio (quantos anos de PIB cada mun tem)")
        show(f"""
        SELECT anos_pib, count(*) AS n_muns FROM (
          SELECT cod_mun, count(DISTINCT {ano_col}) AS anos_pib
          FROM read_parquet('{p}')
          GROUP BY cod_mun
        ) GROUP BY anos_pib ORDER BY anos_pib
        """)
    else:
        print("  [AVISO] coluna de ano nao encontrada (nem 'ano' nem 'ano_epi')")

# ---------- S6: populacao ----------
if "pop" in F and F["pop"].exists():
    p = F["pop"].as_posix()
    sep("S6. POPULACAO - ESTRUTURA E COBERTURA")
    sub("sample (3 linhas)")
    show(f"SELECT * FROM read_parquet('{p}') LIMIT 3", max_rows=5)

    cols = pq.read_schema(F["pop"]).names
    ano_col = "ano" if "ano" in cols else ("ano_epi" if "ano_epi" in cols else None)

    if ano_col:
        sub("cobertura por ano")
        show(f"""
        SELECT {ano_col} AS ano, count(*) AS linhas,
               count(DISTINCT cod_mun) AS muns
        FROM read_parquet('{p}')
        GROUP BY {ano_col} ORDER BY {ano_col}
        """)
    else:
        print("  [AVISO] coluna de ano nao encontrada")

# ---------- S7: IDHM / GINI ----------
for key in ["idhm", "gini"]:
    if key in F and F[key].exists():
        p = F[key].as_posix()
        sep("S7. " + key.upper() + " - ESTRUTURA")
        sub("sample (3 linhas)")
        show(f"SELECT * FROM read_parquet('{p}') LIMIT 3", max_rows=5)

        cols = pq.read_schema(F[key]).names
        ano_col = "ano" if "ano" in cols else ("ano_epi" if "ano_epi" in cols else None)

        if ano_col:
            sub("cobertura por ano")
            show(f"""
            SELECT {ano_col} AS ano, count(*) AS linhas,
                   count(DISTINCT cod_mun) AS muns
            FROM read_parquet('{p}')
            GROUP BY {ano_col} ORDER BY {ano_col}
            """)
        else:
            print("  [AVISO] coluna de ano nao encontrada")

# ---------- S8: clima 2024/2025 ----------
if "clima" in F and F["clima"].exists():
    p = F["clima"].as_posix()
    sep("S8. CLIMA - QUALIDADE 2024/2025 POR SEMANA (detectar truncamento)")
    show(f"""
    SELECT ano_epi, sem_epi,
           count(*) AS linhas,
           sum(CASE WHEN pr_sum IS NOT NULL THEN 1 ELSE 0 END) AS pr_ok,
           avg(n_dias_pr)   AS media_dias_pr,
           avg(n_dias_tmax) AS media_dias_tmax
    FROM read_parquet('{p}')
    WHERE ano_epi IN (2024, 2025)
    GROUP BY ano_epi, sem_epi ORDER BY ano_epi, sem_epi
    """, max_rows=130)

# ---------- S9: SINAN 2025 semanal ----------
if "base" in F and F["base"].exists():
    b = F["base"].as_posix()
    sep("S9. SINAN 2025 - DISTRIBUICAO SEMANAL (detectar atraso de notificacao)")
    show(f"""
    SELECT sem_epi,
           sum(casos_notificados) AS notif,
           sum(casos_confirmados) AS conf,
           sum(casos_descartados) AS desc,
           sum(obitos_dengue)     AS obitos
    FROM read_parquet('{b}')
    WHERE ano_epi = 2025
    GROUP BY sem_epi ORDER BY sem_epi
    """, max_rows=60)

# ---------- S10: ETO ----------
if "base" in F and F["base"].exists():
    b = F["base"].as_posix()
    sep("S10. ETO 2020-2025 - COBERTURA")
    show(f"""
    SELECT ano_epi,
           count(*) AS linhas,
           sum(CASE WHEN eto_sum      IS NOT NULL THEN 1 ELSE 0 END) AS eto_ok,
           sum(CASE WHEN eto_sum_lag1 IS NOT NULL THEN 1 ELSE 0 END) AS eto_lag1_ok,
           sum(CASE WHEN eto_sum_lag4 IS NOT NULL THEN 1 ELSE 0 END) AS eto_lag4_ok
    FROM read_parquet('{b}')
    WHERE ano_epi >= 2020
    GROUP BY ano_epi ORDER BY ano_epi
    """)

# ---------- S11: cross-check municipios + formato cod_mun ----------
sep("S11. CROSS-CHECK - MUNICIPIOS POR FONTE")
try:
    q = (
        "SELECT 'base' AS fonte, count(DISTINCT cod_mun) AS muns FROM read_parquet('{0}') "
        "UNION ALL SELECT 'pib', count(DISTINCT cod_mun) FROM read_parquet('{1}') "
        "UNION ALL SELECT 'pop', count(DISTINCT cod_mun) FROM read_parquet('{2}') "
        "UNION ALL SELECT 'mun', count(DISTINCT cod_mun) FROM read_parquet('{3}')"
    ).format(F["base"].as_posix(), F["pib"].as_posix(),
             F["pop"].as_posix(), F["mun"].as_posix())
    con.sql(q).show(max_rows=10)
except Exception as e:
    print("  [ERRO] " + str(e))

sep("S11b. FORMATO DE COD_MUN POR FONTE (detectar 6 vs 7 digitos)")
for name in ["base", "pib", "pop", "mun"]:
    if name in F and F[name].exists():
        sub(name)
        show(f"""
        SELECT LENGTH(CAST(cod_mun AS VARCHAR)) AS n_digitos, count(*) AS n
        FROM read_parquet('{F[name].as_posix()}')
        GROUP BY n_digitos ORDER BY n_digitos
        """, max_rows=10)

# ---------- S12: resumo ----------
sep("S12. RESUMO / DECISOES A TOMAR")
print("""
1) PIB 2022-2023: baixar do FTP IBGE (Pib_Municipios/2022_2023/xlsx).
   PIB 2024-2025: sem publicacao oficial -> manter NaN.

2) Populacao 2025: conferir em S6 se todos os 5.571 municipios tem valor.

3) Clima 2025: conferir em S8 as ultimas semanas. Se media_dias_pr
   estiver caindo em dez/2025, re-baixar NASA POWER para dez/2025.

4) SINAN 2025: conferir em S9 se as ultimas semanas tem casos. Se
   estiverem zeradas/baixas, e atraso de notificacao -> declarar 2025
   como parcial, NAO preencher.

5) ETO 2021-2025: conferir em S10. Decidir Hargreaves vs restringir
   analises com ETO a 2000-2020.

6) IDHM/Gini pos-2010: forward-fill ja aplicado. Nao preencher.

7) Semanas com 53: S4 mostra n_sem por ano. Se algum ano tiver 53
   semanas distintas, e transicao CDC normal - nao e erro.

8) Formato cod_mun: S11b mostra. Se PIB/pop tiverem 6 digitos, precisamos
   do mesmo mapa 6->7 do SINAN antes do merge.

Reporte as saidas para a proxima sessao.
""")