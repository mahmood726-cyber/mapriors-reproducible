# INSTRUMENT (post-hoc, A4 analysis): RBesT automixfit applied to pseudo-draws from the PAGE's exact quadrature predictive.
# Rscript e2.R <tables_dir> <archive_root> <out_dir> <seeds csv> [ids...]
.libPaths(c("C:/Users/User/lanes/p36-mapriors/Rlib", .libPaths()))
suppressMessages({library(RBesT); library(jsonlite)})
a <- commandArgs(TRUE); tdir <- a[1]; root <- a[2]; odir <- a[3]; seeds <- as.integer(strsplit(a[4], ",")[[1]]); ids <- a[-(1:4)]
dir.create(odir, showWarnings = FALSE)
files <- list.files(tdir, pattern = "^[A-Za-z0-9_.]+[.]json$", full.names = TRUE)
files <- files[!grepl("_instrument", files)]
if (length(ids)) files <- files[sub("[.]json$", "", basename(files)) %in% ids]
files <- files[!file.exists(file.path(odir, basename(files)))]  # resume
N <- 80000L
mkmix <- function(comps, binary, sigma) {
  if (binary) do.call(mixbeta, lapply(comps, function(c) c(c$w, c$a, c$b)))
  else { m <- do.call(mixnorm, lapply(comps, function(c) c(c$w, c$m, c$s))); sigma(m) <- sigma; m }
}
rob_ess <- function(mix, binary, sigma) {
  if (binary) { r <- robustify(mix, weight = 0.2, mean = 0.5); suppressWarnings(as.numeric(ess(r, "morita"))) }
  else { mm <- summary(mix)[["mean"]]; r <- suppressMessages(robustify(mix, weight = 0.2, mean = mm, sigma = sigma)); suppressWarnings(as.numeric(ess(r, "morita", sigma = sigma))) }
}
for (f in files) {
  t0 <- proc.time()[["elapsed"]]
  tb <- fromJSON(f); id <- tb$id; binary <- isTRUE(tb$binary); sigma <- tb$sigma
  keep <- c(TRUE, diff(tb$cdf) > 0); x <- tb$x[keep]; p <- tb$cdf[keep]
  inv <- splinefun(p, x, method = "monoH.FC")
  u <- (seq_len(N) - 0.5) / N; lat <- inv(pmin(pmax(u, min(p)), max(p)))
  draws <- if (binary) plogis(lat) else lat
  app <- fromJSON(file.path(root, "app_out", "fixed_20261031", paste0(id, ".json")), simplifyVector = FALSE)
  ref <- fromJSON(file.path(root, "reference", paste0(id, ".json")), simplifyVector = FALSE)
  appmix <- mkmix(app$B2$mixture$comps, binary, sigma)
  out <- list(id = id, binary = binary, N = N, draws_mean = mean(draws), draws_sd = sd(draws),
    app_pred_mean = tb$pred$mean, app_pred_sd = tb$pred$sd,
    app_B2_ess = app$B2$ess_robust_0_2, R_ref_ess = ref$A2$robust[[which(sapply(ref$A2$robust, `[[`, "weight") == 0.2)]]$result$ess$morita,
    R_ess_on_app_mixture = rob_ess(appmix, binary, sigma), app_K = length(app$B2$mixture$comps), R_ref_K = length(ref$automixfit$components),
    app_min_ab = if (binary) min(unlist(lapply(app$B2$mixture$comps, function(c) c(c$a, c$b)))) else NA,
    fits = list())
  for (s in seeds) {
    set.seed(s); d <- sample(draws)
    mix <- suppressWarnings(suppressMessages(automixfit(d, type = if (binary) "beta" else "norm")))
    if (!binary) sigma(mix) <- sigma
    out$fits[[length(out$fits) + 1]] <- list(seed = s, K = ncol(mix), ess = rob_ess(mix, binary, sigma),
      comps = lapply(seq_len(ncol(mix)), function(j) as.list(mix[, j])))
  }
  out$seconds <- proc.time()[["elapsed"]] - t0
  write_json(out, file.path(odir, paste0(id, ".json")), auto_unbox = TRUE, digits = NA, pretty = TRUE)
  cat(id, "app", out$app_B2_ess, "Rref", out$R_ref_ess, "R_on_appmix", out$R_ess_on_app_mixture, "E2", sapply(out$fits, `[[`, "ess"), "K", sapply(out$fits, `[[`, "K"), round(out$seconds), "s\n")
}
cat("R", R.version.string, "RBesT", as.character(packageVersion("RBesT")), "\n")
