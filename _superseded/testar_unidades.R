# ============================================================
# Validação de unidades do BR-DWGD (brclimr)
# ============================================================

library(brclimr)
library(dplyr)
library(tidyr)

# --- Municípios de referência (clima conhecido) ---
# São Paulo: 3550308 — subtropical, ~1500mm/ano, ETO ~3-4mm/dia
# Manaus: 1302603 — equatorial, ~2300mm/ano, ETO ~3-4mm/dia
# Porto Alegre: 4314902 — subtropical úmido, ~1400mm/ano
municipios <- c(
  "São Paulo"    = 3550308,
  "Manaus"       = 1302603,
  "Porto Alegre" = 4314902
)

# --- Períodos com referência conhecida (INMET) ---
# Janeiro/2020 — verão, chuvas intensas em SP e AM
data_ini <- as.Date("2020-01-01")
data_fim <- as.Date("2020-01-31")

# --- Função para extrair e resumir ---
testar_municipio <- function(nome, cod) {
  cat("\n========================================\n")
  cat("MUNICÍPIO:", nome, "(", cod, ")\n")
  cat("========================================\n")

  # Precipitação
  pr <- fetch_data(code_muni = cod, product = "brdwgd",
                   indicator = "pr", statistics = "sum",
                   date_start = data_ini, date_end = data_fim)
  cat(sprintf("\n[pr_sum]  dias com dado: %d\n", nrow(pr)))
  cat(sprintf("  Min: %.2f | Mediana: %.2f | Max: %.2f | SOMA MÊS: %.2f\n",
              min(pr$value, na.rm=T), median(pr$value, na.rm=T),
              max(pr$value, na.rm=T), sum(pr$value, na.rm=T)))

  # ETO
  eto <- fetch_data(code_muni = cod, product = "brdwgd",
                    indicator = "eto", statistics = "sum",
                    date_start = data_ini, date_end = data_fim)
  cat(sprintf("\n[eto_sum] dias com dado: %d\n", nrow(eto)))
  cat(sprintf("  Min: %.4f | Mediana: %.4f | Max: %.4f | SOMA MÊS: %.4f\n",
              min(eto$value, na.rm=T), median(eto$value, na.rm=T),
              max(eto$value, na.rm=T), sum(eto$value, na.rm=T)))

  # Tmax
  tmax <- fetch_data(code_muni = cod, product = "brdwgd",
                     indicator = "tmax", statistics = "mean",
                     date_start = data_ini, date_end = data_fim)
  cat(sprintf("\n[tmax_mean]\n"))
  cat(sprintf("  Min: %.2f | Mediana: %.2f | Max: %.2f\n",
              min(tmax$value, na.rm=T), median(tmax$value, na.rm=T),
              max(tmax$value, na.rm=T)))

  # Tmin
  tmin <- fetch_data(code_muni = cod, product = "brdwgd",
                     indicator = "tmin", statistics = "mean",
                     date_start = data_ini, date_end = data_fim)
  cat(sprintf("\n[tmin_mean]\n"))
  cat(sprintf("  Min: %.2f | Mediana: %.2f | Max: %.2f\n",
              min(tmin$value, na.rm=T), median(tmin$value, na.rm=T),
              max(tmin$value, na.rm=T)))

  # Umidade relativa
  rh <- fetch_data(code_muni = cod, product = "brdwgd",
                   indicator = "rh", statistics = "mean",
                   date_start = data_ini, date_end = data_fim)
  cat(sprintf("\n[rh_mean]\n"))
  cat(sprintf("  Min: %.2f | Mediana: %.2f | Max: %.2f\n",
              min(rh$value, na.rm=T), median(rh$value, na.rm=T),
              max(rh$value, na.rm=T)))

  # Radiação solar
  rs <- fetch_data(code_muni = cod, product = "brdwgd",
                   indicator = "rs", statistics = "mean",
                   date_start = data_ini, date_end = data_fim)
  cat(sprintf("\n[rs_mean]\n"))
  cat(sprintf("  Min: %.2f | Mediana: %.2f | Max: %.2f\n",
              min(rs$value, na.rm=T), median(rs$value, na.rm=T),
              max(rs$value, na.rm=T)))
}

# --- Executa para os 3 municípios ---
for (i in seq_along(municipios)) {
  testar_municipio(names(municipios)[i], municipios[i])
}

# ============================================================
# REFERÊNCIAS PARA COMPARAÇÃO (INMET, janeiro/2020)
# ============================================================
cat("\n\n========================================\n")
cat("VALORES DE REFERÊNCIA (INMET jan/2020)\n")
cat("========================================\n")
cat("São Paulo (Mirante de Santana):\n")
cat("  Chuva acumulada: ~280 mm | Tmax méd: ~29°C | Tmin méd: ~20°C\n")
cat("Manaus:\n")
cat("  Chuva acumulada: ~260 mm | Tmax méd: ~32°C | Tmin méd: ~24°C\n")
cat("Porto Alegre:\n")
cat("  Chuva acumulada: ~110 mm | Tmax méd: ~31°C | Tmin méd: ~21°C\n")
cat("\nETO típica de verão no Brasil: 3 a 5 mm/dia (~90-150 mm/mês)\n")
cat("RH típica: 70-90% em SP/AM, 65-80% em POA\n")
cat("Radiação solar típica: 15-25 MJ/m²/dia\n")