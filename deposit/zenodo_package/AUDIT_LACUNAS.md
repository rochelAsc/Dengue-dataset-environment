# Auditoria de lacunas — principal (auto)

**Arquivo**: `data/processed/base_analitica_dengue_2000_2025.parquet`
**Método**: duckdb read_parquet aggregates
**Verdict**: **PASS**

## 1. Integridade

| Check | Observed | Expected | OK |
|---|---:|---:|:---:|
| ncols | 80 | 80 | yes |
| nrows | 7,604,415 | 7,604,415 | yes |
| municipios | 5,571 | 5,571 | yes |
| SUM(casos_confirmados) | 21,587,091 | 21,587,091 | yes |
| unique (cod_mun, ano_epi, sem_epi) | 7,604,415 | =nrows 7,604,415 | yes |

## 2. Null profile (top 25 by null count)

| Column | Nulls | Null % |
|---|---:|---:|
| `pib_mil_reais` | 1,191,654 | 15.6706 |
| `pib_per_capita` | 1,191,654 | 15.6706 |
| `pib_source` | 1,191,654 | 15.6706 |
| `tmed_mean_lag4` | 92,226 | 1.2128 |
| `tmed_mean_lag3` | 86,655 | 1.1395 |
| `tmax_mean_lag4` | 83,634 | 1.0998 |
| `tmed_mean_lag1` | 81,084 | 1.0663 |
| `tmed_mean_lag2` | 81,084 | 1.0663 |
| `tmax_mean_lag3` | 78,063 | 1.0265 |
| `tmin_mean_lag4` | 77,190 | 1.0151 |
| `tmed_mean` | 75,513 | 0.993 |
| `eto_sum_lag4` | 75,060 | 0.9871 |
| `rh_mean_lag4` | 73,968 | 0.9727 |
| `tmax_mean_lag1` | 72,492 | 0.9533 |
| `tmax_mean_lag2` | 72,492 | 0.9533 |
| `rs_mean` | 72,291 | 0.9506 |
| `tmin_mean_lag3` | 71,619 | 0.9418 |
| `eto_sum_lag3` | 69,489 | 0.9138 |
| `rh_mean_lag3` | 68,397 | 0.8994 |
| `tmax_mean` | 66,921 | 0.88 |
| `tmin_mean_lag1` | 66,048 | 0.8685 |
| `tmin_mean_lag2` | 66,048 | 0.8685 |
| `eto_sum_lag1` | 63,918 | 0.8405 |
| `eto_sum_lag2` | 63,918 | 0.8405 |
| `rh_mean_lag1` | 62,826 | 0.8262 |

## 3. Flag distributions

### `eto_source`

| Value | N |
|---|---:|
| `brdwgd_original` | 6,016,680 |
| `brdwgd_zenodo` | 1,051,407 |
| `hargreaves_calibrado` | 525,186 |
| `missing_2024_2025` | 5,571 |
| `missing_brdwgd_gap` | 5,571 |

### `clima_source`

| Value | N |
|---|---:|
| `brdwgd_original` | 6,016,680 |
| `brdwgd_zenodo` | 1,051,407 |
| `nasa_power` | 536,328 |

### `pib_source`

| Value | N |
|---|---:|
| `sidra_5938` | 5,827,911 |
| `None` | 1,191,654 |
| `ibge_2022_2023` | 584,850 |

### `sinan_status`

| Value | N |
|---|---:|
| `consolidated` | 7,298,010 |
| `provisional` | 295,263 |
| `None` | 11,142 |

### `is_transition_week`

| Value | N |
|---|---:|
| `false` | 7,593,273 |
| `true` | 11,142 |

## 4. Expected lacuna tests (doc 00 §6)

| Test | Status | Detail |
|---|---|---|
| eto_sum null cells (~00 §6.1) | **confirmed** | `{'observed': 58347, 'expected': 58347}` |
| eto_source=missing_2024_2025 rows | **confirmed** | `{'observed': 5571, 'expected': 5571}` |
| eto_source=missing_brdwgd_gap rows | **confirmed** | `{'observed': 5571, 'expected': 5571}` |
| eto_sum null where eto_source=brdwgd_original | **confirmed** | `{'observed': 47205, 'expected': 47205}` |
| pib_mil_reais null cells (~00 §6.2) | **confirmed** | `{'observed': 1191654, 'expected': 1191654}` |
| pib null share ano_epi=2000 | **confirmed** | `{'observed_nulls': 295263, 'observed_pct': 100.0, 'expected': 'near 100% for 2000/2001/2024/2025'}` |
| pib null share ano_epi=2001 | **confirmed** | `{'observed_nulls': 295263, 'observed_pct': 100.0, 'expected': 'near 100% for 2000/2001/2024/2025'}` |
| pib null share ano_epi=2024 | **confirmed** | `{'observed_nulls': 289692, 'observed_pct': 100.0, 'expected': 'near 100% for 2000/2001/2024/2025'}` |
| pib null share ano_epi=2025 | **confirmed** | `{'observed_nulls': 295263, 'observed_pct': 100.0, 'expected': 'near 100% for 2000/2001/2024/2025'}` |
| Guamare/RN 2012 pib_mil_reais < 0 | **confirmed** | `{'observed': 52, 'expected': 52}` |
| idhm null cells (~00 §6.3) | **confirmed** | `{'observed': 20683, 'expected': 20683}` |
| gini null cells (approx same order as idhm) | **confirmed** | `{'observed': 20683, 'expected_approx': 20683}` |
| transition week 1999-W52 present | **confirmed** | `{'observed_rows': 5571, 'expected': 5571}` |
| transition week 2026-W01 present | **confirmed** | `{'observed_rows': 5571, 'expected': 5571}` |

### ETo nulls by `eto_source`

| eto_source | eto_nulls | n |
|---|---:|---:|
| `brdwgd_original` | 47,205 | 6,016,680 |
| `missing_brdwgd_gap` | 5,571 | 5,571 |
| `missing_2024_2025` | 5,571 | 5,571 |
| `brdwgd_zenodo` | 0 | 1,051,407 |
| `hargreaves_calibrado` | 0 | 525,186 |

## 5. Unexpected / exploratory

- **eto_source=unknown**: status=`ok` — `{'n': 0, 'note': 'historical BUG-F2; should be 0 on live base'}`
- **populacao_total nulls**: status=`ok` — `{'n': 12452, 'null_pct': 0.1637, 'note': 'doc suggests ~100% coverage; tiny transition-week NaNs may be ok'}`
- **tmax_mean yearly null_pct**: status=`ok` — `{'note': 'no year >5% null outside 1999/2026'}`
- **tmin_mean yearly null_pct**: status=`ok` — `{'note': 'no year >5% null outside 1999/2026'}`
- **pr_sum yearly null_pct**: status=`ok` — `{'note': 'no year >5% null outside 1999/2026'}`
- **rh_mean yearly null_pct**: status=`ok` — `{'note': 'no year >5% null outside 1999/2026'}`
- **rs_mean yearly null_pct**: status=`ok` — `{'note': 'no year >5% null outside 1999/2026'}`
- **tmax_mean by regiao_sigla**: status=`ok` — `{'detail': [{'regiao': 'S', 'null_pct': 1.2395, 'n': 1625715}, {'regiao': 'CO', 'null_pct': 1.0183, 'n': 637455}, {'regiao': 'NE', 'null_pct': 0.8637, 'n': 2448810}, {'regiao': 'SE', 'null_pct': 0.7015, 'n': 2276820}, {'regiao': 'N', 'null_pct': 0.5128, 'n': 614250}, {'regiao': None, 'null_pct': 0.5128, 'n': 1365}]}`
- **tmin_mean by regiao_sigla**: status=`ok` — `{'detail': [{'regiao': 'S', 'null_pct': 1.1074, 'n': 1625715}, {'regiao': 'NE', 'null_pct': 0.8637, 'n': 2448810}, {'regiao': 'N', 'null_pct': 0.6877, 'n': 614250}, {'regiao': 'SE', 'null_pct': 0.6072, 'n': 2276820}, {'regiao': 'CO', 'null_pct': 0.5128, 'n': 637455}, {'regiao': None, 'null_pct': 0.5128, 'n': 1365}]}`
- **pr_sum by regiao_sigla**: status=`ok` — `{'detail': [{'regiao': 'CO', 'null_pct': 0.5128, 'n': 637455}, {'regiao': 'S', 'null_pct': 0.5128, 'n': 1625715}, {'regiao': None, 'null_pct': 0.5128, 'n': 1365}, {'regiao': 'SE', 'null_pct': 0.5128, 'n': 2276820}, {'regiao': 'N', 'null_pct': 0.5128, 'n': 614250}, {'regiao': 'NE', 'null_pct': 0.5128, 'n': 2448810}]}`
- **rh_mean by regiao_sigla**: status=`ok` — `{'detail': [{'regiao': 'CO', 'null_pct': 1.0183, 'n': 637455}, {'regiao': 'NE', 'null_pct': 0.8637, 'n': 2448810}, {'regiao': 'S', 'null_pct': 0.8431, 'n': 1625715}, {'regiao': 'SE', 'null_pct': 0.56, 'n': 2276820}, {'regiao': 'N', 'null_pct': 0.5128, 'n': 614250}, {'regiao': None, 'null_pct': 0.5128, 'n': 1365}]}`
- **rs_mean by regiao_sigla**: status=`ok` — `{'detail': [{'regiao': 'N', 'null_pct': 1.7368, 'n': 614250}, {'regiao': 'CO', 'null_pct': 1.1868, 'n': 637455}, {'regiao': 'SE', 'null_pct': 0.8902, 'n': 2276820}, {'regiao': 'NE', 'null_pct': 0.8637, 'n': 2448810}, {'regiao': 'S', 'null_pct': 0.7771, 'n': 1625715}, {'regiao': None, 'null_pct': 0.5128, 'n': 1365}]}`
- **columns with >1% null outside known gap set**: status=`ok` — `{'columns': []}`
