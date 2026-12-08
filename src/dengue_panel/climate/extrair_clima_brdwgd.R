# ============================================================
# Extração de dados climáticos diários do BR-DWGD via brclimr
# Período: 2000-01-01 a 2020-07-31
# Salva um Parquet por lote (evita erro de memory-map no Windows)
# Com guards para lotes vazios e falhas individuais de municípios
# ============================================================

library(brclimr)
library(arrow)
library(dplyr)
library(purrr)
library(furrr)
library(future)

# --- 1. Configurações ---
# --- path formalize (repo-relative) ---
cmd_args <- commandArgs(trailingOnly = FALSE)
file_arg <- sub("^--file=", "", cmd_args[grep("^--file=", cmd_args)])
SCRIPT_DIR <- if (length(file_arg)) dirname(normalizePath(file_arg)) else getwd()
BASE_DIR <- normalizePath(file.path(SCRIPT_DIR, ".."), winslash = "/", mustWork = FALSE)

CAMINHO_POP <- file.path(BASE_DIR, "raw/population", "dados_populacao_parquet", "pop_mun_ano.parquet")
DIR_SAIDA   <- file.path(BASE_DIR, "raw/climate", "parquets")
DIR_LOTES   <- file.path(DIR_SAIDA, "lotes")
dir.create(DIR_LOTES, showWarnings = FALSE, recursive = TRUE)

ARQ_PROGRESSO <- file.path(DIR_SAIDA, "progresso_municipios.txt")
ARQ_DIARIO    <- file.path(DIR_SAIDA, "dados_clima_brdwgd_diario.parquet")

message("Carregando lista de municípios...")
pop <- read_parquet(CAMINHO_POP)
todos_municipios <- unique(as.character(pop$cod_mun))
message("Municípios totais: ", length(todos_municipios))

# Retomada: lê do arquivo texto
if (file.exists(ARQ_PROGRESSO)) {
  processados <- readLines(ARQ_PROGRESSO)
  lista_municipios <- setdiff(todos_municipios, processados)
  message("Já processados: ", length(processados))
  message("Faltam: ", length(lista_municipios))
} else {
  lista_municipios <- todos_municipios
  message("Iniciando do zero.")
}

if (length(lista_municipios) == 0) {
  message("Todos os municípios já foram processados! Consolidando...")
} else {
  data_inicio <- as.Date("2000-01-01")
  data_fim    <- as.Date("2020-07-31")

  indicadores <- c("tmax", "tmin", "pr", "rh", "eto", "rs")

  # --- 2. Função de extração (com guard para data frame vazio) ---
  extrair_municipio <- function(cod_mun) {
    cod_num <- as.numeric(cod_mun)
    resultados <- list()

    for (ind in indicadores) {
      tryCatch({
        df <- fetch_data(
          code_muni  = cod_num,
          product    = "brdwgd",
          indicator  = ind,
          statistics = "mean",
          date_start = data_inicio,
          date_end   = data_fim
        )
        colnames(df)[colnames(df) == "value"] <- ind
        resultados[[ind]] <- df
      }, error = function(e) NULL)
    }

    if (length(resultados) == 0) return(NULL)

    df_final <- Reduce(function(x, y) merge(x, y, by = "date", all = TRUE), resultados)

    # GUARD: merge pode resultar em 0 linhas
    if (is.null(df_final) || nrow(df_final) == 0) return(NULL)

    df_final$cod_mun <- cod_mun
    return(df_final)
  }

  # --- 3. Wrapper seguro: captura falhas individuais ---
  extrair_municipio_safe <- function(cod_mun) {
    tryCatch(
      extrair_municipio(cod_mun),
      error = function(e) {
        message(sprintf("  ⚠ Falha em %s: %s", cod_mun, conditionMessage(e)))
        NULL
      }
    )
  }

  # --- 4. Paralelização ---
  n_workers <- max(1, parallel::detectCores() - 1)
  plan(multisession, workers = n_workers)
  message("Usando ", n_workers, " workers em paralelo.\n")

  # --- 5. Processamento em lotes ---
  TAMANHO_LOTE <- 100
  n_lotes <- ceiling(length(lista_municipios) / TAMANHO_LOTE)
  message("Processando em ", n_lotes, " lotes de ", TAMANHO_LOTE, " municípios.\n")

  # Retomada: descobre o próximo índice de lote livre
  lotes_existentes <- list.files(DIR_LOTES, pattern = "^lote_\\d+\\.parquet$")
  idx_lote_inicial <- length(lotes_existentes) + 1
  message("Próximo índice de lote: ", idx_lote_inicial, "\n")

  inicio_total <- Sys.time()

  for (i in seq_len(n_lotes)) {
    idx_ini <- (i - 1) * TAMANHO_LOTE + 1
    idx_fim <- min(i * TAMANHO_LOTE, length(lista_municipios))
    lote <- lista_municipios[idx_ini:idx_fim]

    arq_lote <- file.path(DIR_LOTES,
                          sprintf("lote_%04d.parquet", idx_lote_inicial + i - 1))

    message(sprintf("[Lote %d/%d] Municípios %d-%d (%s)",
                    i, n_lotes, idx_ini, idx_fim,
                    format(Sys.time(), "%H:%M:%S")))

    base_lote <- future_map_dfr(
      lote,
      extrair_municipio_safe,
      .progress = FALSE,
      .options = furrr_options(seed = TRUE)
    )

    if (nrow(base_lote) > 0) {
      base_lote$date <- as.Date(base_lote$date)
      write_parquet(base_lote, arq_lote)

      # Append no arquivo texto de progresso
      write(lote, file = ARQ_PROGRESSO, append = TRUE)

      message(sprintf("  ✓ %d municípios salvos em %s (%d linhas)",
                      length(lote), basename(arq_lote), nrow(base_lote)))
    } else {
      message(sprintf("  ⚠ Lote %d sem dados. Municípios ainda marcados como processados.",
                      i))
      # Marca mesmo assim para não repetir infinitamente
      write(lote, file = ARQ_PROGRESSO, append = TRUE)
    }

    decorrido <- as.numeric(difftime(Sys.time(), inicio_total, units = "mins"))
    media_min <- decorrido / i
    restante <- media_min * (n_lotes - i)
    message(sprintf("  Tempo decorrido: %.1f min | Estimativa restante: %.1f min\n",
                    decorrido, restante))
  }
}

# --- 6. Consolidação final ---
message("\n=== CONSOLIDANDO LOTES ===")
lotes <- list.files(DIR_LOTES, pattern = "^lote_\\d+\\.parquet$", full.names = TRUE)
message("Total de lotes: ", length(lotes))

if (length(lotes) > 0) {
  base_final <- map_dfr(lotes, read_parquet)
  message("Total de registros: ", nrow(base_final))
  message("Municípios únicos: ", length(unique(base_final$cod_mun)))
  message("Período: ", min(base_final$date), " a ", max(base_final$date))

  write_parquet(base_final, ARQ_DIARIO)
  message("✓ Consolidado salvo em: ", ARQ_DIARIO)
} else {
  message("⚠ Nenhum lote encontrado.")
}