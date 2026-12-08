library(brclimr)

testar <- function(nome, cod) {
  cat("\n========================================\n")
  cat("MUNICÍPIO:", nome, "\n")
  cat("========================================\n")

  # PR com MEAN em vez de SUM
  pr_mean <- fetch_data(code_muni = cod, product = "brdwgd",
                        indicator = "pr", statistics = "mean",
                        date_start = as.Date("2020-01-01"),
                        date_end = as.Date("2020-01-31"))

  cat(sprintf("\n[pr_mean] mediana diária: %.2f | soma mensal: %.2f\n",
              median(pr_mean$value, na.rm=T), sum(pr_mean$value, na.rm=T)))

  # ETO com MEAN
  eto_mean <- fetch_data(code_muni = cod, product = "brdwgd",
                         indicator = "eto", statistics = "mean",
                         date_start = as.Date("2020-01-01"),
                         date_end = as.Date("2020-01-31"))

  cat(sprintf("[eto_mean] mediana diária: %.4f | soma mensal: %.4f\n",
              median(eto_mean$value, na.rm=T), sum(eto_mean$value, na.rm=T)))

  # Também vamos olhar o COUNT (número de pixels por município)
  # Se disponível, isso confirma a hipótese de soma espacial
  tryCatch({
    pr_count <- fetch_data(code_muni = cod, product = "brdwgd",
                           indicator = "pr", statistics = "count",
                           date_start = as.Date("2020-01-01"),
                           date_end = as.Date("2020-01-01"))
    cat(sprintf("[pr_count] nº de pixels: %d\n", as.integer(pr_count$value[1])))
  }, error = function(e) {
    cat("[pr_count] não disponível\n")
  })
}

testar("São Paulo",    3550308)
testar("Manaus",       1302603)
testar("Porto Alegre", 4314902)

cat("\n========================================\n")
cat("REFERÊNCIAS\n")
cat("========================================\n")
cat("Se pr_mean mediana ≈ 5-15 mm/dia → CORRETO, usar statistics='mean'\n")
cat("Se pr_mean ≈ 50-200 mm/dia → ainda com problema\n")
cat("Se pr_count ≈ 10-50 → hipótese de soma espacial confirmada\n")