# teste_brclimr.R
suppressPackageStartupMessages(library(brclimr))

cat("=== Funcoes exportadas pelo brclimr ===\n")
print(ls("package:brclimr"))
cat("\n")

# Se fetch_data existir, testa; caso contrario, avisa
if (!exists("fetch_data", where = "package:brclimr")) {
  cat("[ERRO] fetch_data() NAO existe nesta versao do brclimr.\n")
  cat("Use as funcoes listadas acima.\n")
  quit(status = 1)
}

teste <- function(d) {
  tryCatch({
    x <- fetch_data(code_muni = 3304557, product = "brdwgd",
                    indicator = "tmax", statistics = "mean",
                    date_start = as.Date(d), date_end = as.Date(d))
    if (is.null(x) || nrow(x) == 0) return("VAZIO")
    return(paste("OK:", nrow(x), "linha(s), data:", x[[1]][1]))
  }, error = function(e) return(paste("ERRO:", conditionMessage(e))))
}

datas <- c("2023-12-31", "2024-01-15", "2024-03-20",
           "2024-04-01", "2024-12-31", "2025-01-01")
cat("=== Teste de cobertura por data ===\n")
for (d in datas) {
  cat(d, "->", teste(d), "\n")
}
