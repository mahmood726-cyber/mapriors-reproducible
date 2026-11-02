# E3 (post-hoc analysis, PREREG A6): RBesT's own seed-to-seed reproducibility of the B2 quantity
# ess(robustify(automixfit(gMAP fit), 0.2, ...), "morita"), with the PREREG oracle settings (4 x 20000 draws, thin 1).
# Replicate j = 0 uses the preregistered seed (must reproduce reference/<id>.json exactly; a control on this script);
# replicates j = 1..5 use seed + 1000 * j. Grid configurations only (data from corpus/manifest.json).
# Rscript e3.R <archive_root> <out_dir> <ids...>
.libPaths(c("C:/Users/User/lanes/p36-mapriors/Rlib", .libPaths()))
suppressMessages({library(RBesT); library(jsonlite)})
a <- commandArgs(TRUE); root <- a[1]; odir <- a[2]; ids <- a[-(1:2)]
dir.create(odir, showWarnings = FALSE)
options(RBesT.MC.chains = 4L, RBesT.MC.warmup = 2000L, RBesT.MC.iter = 22000L, RBesT.MC.thin = 1L)
man <- fromJSON(file.path(root, "corpus", "manifest.json"), simplifyVector = FALSE)
for (c in man$configurations) {
  if (!(c$id %in% ids) || file.exists(file.path(odir, paste0(c$id, ".json")))) next
  stopifnot(c$source == "2b" || c$source == "2c")
  d <- as.data.frame(lapply(c$data, function(x) as.numeric(unlist(x)))); d$study <- seq_len(nrow(d))
  binary <- c$family == "binary"
  ref <- fromJSON(file.path(root, "reference", paste0(c$id, ".json")), simplifyVector = FALSE)
  Rref <- NULL; for (x in ref$A2$robust) if (abs(x$weight - 0.2) < 1e-12) Rref <- x$result$ess$morita
  reps <- list()
  for (j in 0:5) {
    seed <- c$seed + 1000L * j; set.seed(seed); t0 <- proc.time()[["elapsed"]]
    args <- list(formula = if (binary) cbind(r, n - r) ~ 1 | study else cbind(y, se) ~ 1 | study, data = d,
      family = if (binary) binomial else gaussian, tau.dist = "HalfNormal", tau.prior = cbind(0, c$priors$tau$scale),
      beta.prior = cbind(c$priors$beta$mean, c$priors$beta$sd), cores = 1L)
    w <- character(); fit <- withCallingHandlers(do.call(gMAP, args), warning = function(x) { w <<- c(w, conditionMessage(x)); invokeRestart("muffleWarning") })
    div <- sum(unclass(fit$draws_diag)[, , "divergent__"])
    mix <- suppressMessages(automixfit(fit))
    if (!binary) sigma(mix) <- c$sigma
    mm <- summary(mix)[["mean"]]
    rob <- if (binary) robustify(mix, weight = 0.2, mean = 0.5) else suppressMessages(robustify(mix, weight = 0.2, mean = mm, sigma = c$sigma))
    e <- suppressWarnings(as.numeric(if (binary) ess(rob, "morita") else ess(rob, "morita", sigma = c$sigma)))
    reps[[j + 1]] <- list(j = j, seed = seed, K = ncol(mix), ess = e, divergences = div, map_mean = mm, map_sd = summary(mix)[["sd"]],
      seconds = proc.time()[["elapsed"]] - t0)
    cat(c$id, "j", j, "seed", seed, "K", ncol(mix), "ess", format(e, digits = 10), "div", div, "\n"); flush.console()
  }
  app <- fromJSON(file.path(root, "app_out", "fixed", paste0(c$id, ".json")), simplifyVector = FALSE)$B2$ess_robust_0_2
  out <- list(id = c$id, R_reference = Rref, replicate0_reproduces_reference = isTRUE(all.equal(reps[[1]]$ess, Rref, tolerance = 0)),
    page_new = app, replicates = reps, R_range = range(sapply(reps, `[[`, "ess")))
  write_json(out, file.path(odir, paste0(c$id, ".json")), auto_unbox = TRUE, digits = NA, pretty = TRUE)
}
cat("R", R.version.string, "RBesT", packageDescription("RBesT")$Version, "\n")
