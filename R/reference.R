# Draft C1 oracle. Manager only: Rscript --no-environ R/reference.R
# No package installation/network access. Run only after the machine heavy-job gate.
args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grepl("^--file=", args)])
stopifnot(length(script) == 1L)
lane <- normalizePath(file.path(dirname(script), ".."), mustWork = TRUE)
.libPaths(c(file.path(lane, "Rlib"), .libPaths()))
# oracle_smoke.R sources this script in a dedicated environment.
smoke_mode <- isTRUE(get0("oracle_smoke_mode", inherits = FALSE, ifnotfound = FALSE))
started <- proc.time()[["elapsed"]]
stopifnot(as.character(getRversion()) == "4.6.0")
pins <- c(RBesT = "1.12-0", metafor = "5.2-1", jsonlite = "2.0.0")
for (pkg in names(pins)) {
  # DESCRIPTION preserves CRAN's hyphen spelling; packageVersion normalizes it.
  installed <- packageDescription(pkg)$Version
  if (is.null(installed) || !identical(installed, unname(pins[[pkg]])))
    stop("Version mismatch: ", pkg, "; expected ", pins[[pkg]], "; got ", installed)
}
for (pkg in c(names(pins), "rstan", "StanHeaders", "posterior"))
  if (!requireNamespace(pkg, quietly = TRUE)) stop("Missing package: ", pkg)
versions <- lapply(c(names(pins), "rstan", "StanHeaders", "posterior"), function(p)
  list(package = p, version = packageDescription(p)$Version, path = find.package(p)))
library(RBesT)
set.seed(36)
# RBesT.MC.iter is passed as rstan sampling's TOTAL iter, including warmup.
# Hence 22000 - 2000 = 20000 retained draws/chain, thin=1 (80000 total).
# We additionally assert the actual post-warmup array dimensions, fail-closed.
options(RBesT.MC.chains = 4L, RBesT.MC.warmup = 2000L,
        RBesT.MC.iter = 22000L, RBesT.MC.thin = 1L)
if (smoke_mode) options(RBesT.MC.chains = 1L, RBesT.MC.warmup = 500L,
                        RBesT.MC.iter = 1500L, RBesT.MC.thin = 1L)
mc_names <- grep("^RBesT[.]MC[.]", names(options()), value = TRUE)
mc_options <- setNames(lapply(mc_names, getOption), mc_names)
retained <- (getOption("RBesT.MC.iter") - getOption("RBesT.MC.warmup")) /
  getOption("RBesT.MC.thin")
manifest <- jsonlite::fromJSON(file.path(lane, "corpus/manifest.json"), simplifyVector = FALSE)
configs <- manifest$configurations
stopifnot(manifest$count == 85L, length(configs) == 85L,
          length(unique(vapply(configs, `[[`, "", "id"))) == 85L)
if (smoke_mode) {
  configs <- Filter(function(c) identical(c$id, "AS"), configs)
  stopifnot(length(configs) == 1L)
}
outdir <- if (smoke_mode) tempfile("mapriors-AS-smoke-") else
  Sys.getenv("MAPRIORS_REFERENCE_OUT", unset = file.path(lane, "reference"))
dir.create(outdir, recursive = TRUE, showWarnings = FALSE)
write_json <- function(x, path) jsonlite::write_json(x, path, auto_unbox = TRUE,
  pretty = TRUE, digits = NA, null = "null", na = "null")
write_json(list(R = as.character(getRversion()), packages = versions,
  manifest_sha256 = manifest$sha256, smoke_only = smoke_mode, cores = 1L,
  RBesT_MC_options = mc_options, mcmc = list(chains = getOption("RBesT.MC.chains"),
  warmup = getOption("RBesT.MC.warmup"), iter = getOption("RBesT.MC.iter"),
  retained_per_chain = retained, thin = getOption("RBesT.MC.thin"))),
  file.path(outdir, "session.json"))
cat("Output directory:", outdir, "\n")
nums <- function(x) as.numeric(unlist(x, use.names = FALSE))
assert_finite <- function(x, where) {
  if (is.numeric(x) && any(!is.finite(x))) stop("Non-finite quantity: ", where)
  if (is.list(x)) for (i in seq_along(x)) assert_finite(x[[i]], paste(where, i, sep = "/"))
  invisible(x)
}
get_data <- function(c) {
  if (c$source == "2a") {
    env <- new.env(parent = baseenv())
    utils::data(list = c$dataset, package = "RBesT", envir = env)
    if (!exists(c$dataset, envir = env, inherits = FALSE)) stop("Missing RBesT dataset")
    original <- get(c$dataset, envir = env, inherits = FALSE)
    needed <- if (c$family == "binary") c("study", "n", "r") else c("study", "n", "y")
    if (!all(needed %in% names(original))) stop("Unexpected columns in ", c$dataset,
      ": ", paste(names(original), collapse = ","))
    if (c$family == "binary") {
      d <- data.frame(study = original$study, r = original$r, n = original$n)
    } else {
      stopifnot(identical(c$dataset, "crohn"), c$sigma == 88, all(original$n > 0))
      original$y.se <- 88 / sqrt(original$n)
      d <- data.frame(study = original$study, y = original$y,
                      se = original$y.se, n = original$n)
      attr(d, "data_derivation") <- "RBesT crohn: sigma = 88; y.se = 88 / sqrt(n); se = y.se"
    }
    if (c$id == "AS") stopifnot(nrow(d) == 8L)
  } else {
    d <- as.data.frame(lapply(c$data, nums))
    if (!is.null(c$generator)) {
      g <- c$generator
      z <- qnorm((seq_len(g$k) - 0.5) / g$k)
      if (c$family == "binary") {
        # R round(): IEC 60559 ties-to-even, matching Python round in make_corpus.py.
        expected_r <- round(100 * plogis(qlogis(g$p0) + g$s * z))
        stopifnot(identical(as.numeric(d$r), as.numeric(expected_r)), all(d$n == 100))
      } else {
        # qnorm implementations can differ in the final bits; counts above are EXACT.
        stopifnot(isTRUE(all.equal(d$y, g$m0 + g$s * z, tolerance = 1e-14)),
          isTRUE(all.equal(d$se, rep(1/sqrt(50), g$k), tolerance = 1e-14)), all(d$n == 50))
      }
    }
  }
  if (!"study" %in% names(d)) d$study <- seq_len(nrow(d))
  stopifnot(!anyNA(d$study))
  assert_finite(as.list(d), c$id)
  if (c$family == "binary") stopifnot(all(d$n > 0), all(d$r >= 0 & d$r <= d$n)) else
    stopifnot(all(d$se > 0))
  d
}
# Locate the actual stanfit without depending on one undocumented gMAP slot name.
find_stanfit <- function(x, depth = 0L) {
  if (inherits(x, "stanfit")) return(list(x))
  if (!is.list(x) || depth > 3L) return(list())
  unlist(lapply(x, find_stanfit, depth = depth + 1L), recursive = FALSE)
}
gmap_draws <- function(fit) {
  if (!inherits(fit$draws, "draws_array")) stop("gMAP result has no draws_array (RBesT API changed)")
  stopifnot(identical(fit$metadata_mcmc$save_warmup, FALSE))
  unclass(fit$draws)
}
parameter <- function(draws, name) {
  available <- dimnames(draws)[[3]]
  selected <- which(available %in% c(name, paste0(name, "[1]"), paste0(name, "[1,1]")))
  if (length(selected) != 1L) stop("Expected one intercept-model parameter ", name,
    "; available: ", paste(available, collapse = ","))
  matrix(draws[, , selected], nrow = dim(draws)[1], ncol = dim(draws)[2])
}
stat <- function(x, kind, prob = NULL) {
  estimate <- switch(kind, mean = mean(x), sd = sd(as.vector(x)),
                     quantile = unname(quantile(as.vector(x), prob)))
  # Iteration x chain matrices preserve serial dependence and chain boundaries.
  # All chains contribute to the pooled estimate; do not flatten for MCSE.
  mcse <- switch(kind, mean = posterior::mcse_mean(x), sd = posterior::mcse_sd(x),
                  quantile = posterior::mcse_quantile(x, probs = prob))
  list(value = as.numeric(estimate), mcse = as.numeric(mcse))
}
components <- function(mix, c) {
  required <- if (c$family == "binary") c("w", "a", "b") else c("w", "m", "s")
  if (!all(required %in% rownames(mix))) stop("Unexpected mixture parameterization")
  parts <- lapply(seq_len(ncol(mix)), function(j) as.list(setNames(as.numeric(mix[required, j]), required)))
  list(family = if (c$family == "binary") "beta" else "normal", components = parts,
       sigma = if (c$family == "continuous") RBesT::sigma(mix) else NULL)
}
mixture_summary <- function(mix) {
  s <- summary(mix)
  if (!all(c("mean", "sd") %in% names(s))) stop("Unexpected RBesT mixture summary schema")
  list(mean = unname(s[["mean"]]), sd = unname(s[["sd"]]))
}
evaluate_mix <- function(mix, c, grid, map_mean) {
  binary <- c$family == "binary"
  new_data <- if (binary) list(r = round(0.3 * 40), n = 40) else
    list(m = map_mean + 0.5 * c$sigma, n = 40, sigma = c$sigma)
  updated <- do.call(RBesT::postmix, c(list(mix), new_data))
  ess_args <- if (binary) list() else list(sigma = c$sigma)
  ess_values <- setNames(lapply(c("moment", "morita", "elir"), function(method)
    as.numeric(do.call(RBesT::ess, c(list(mix, method = method), ess_args)))), c("moment", "morita", "elir"))
  list(mixture = components(mix, c), grid = grid,
    density = as.numeric(RBesT::dmix(mix, grid)), cdf = as.numeric(RBesT::pmix(mix, grid)),
    summary = mixture_summary(mix), quantiles = setNames(as.list(as.numeric(
      RBesT::qmix(mix, c(0.025, 0.5, 0.975)))), c("q2.5", "q50", "q97.5")),
    postmix = list(new_data = new_data, mixture = components(updated, c)), ess = ess_values)
}
legacy <- function(d, c) {
  if (nrow(d) < 2L) return(list(applicable = FALSE, reason = "PREREG A1 requires k >= 2"))
  if (c$family == "binary") {
    e <- ifelse(d$r == 0, 0.5, ifelse(d$r == d$n, d$n - 0.5, d$r))
    p <- e/d$n
    yi <- qlogis(p)
    vi <- 1/(d$n*p*(1-p))
  } else { yi <- d$y; vi <- d$se^2 }
  fit <- metafor::rma(yi = yi, vi = vi, method = "REML",
    control = list(threshold = 1e-12, maxiter = 1000))
  list(applicable = TRUE, yi = yi, vi = vi, mu = as.numeric(fit$b),
    se = as.numeric(fit$se), tau2 = fit$tau2, QE = fit$QE)
}
run_one <- function(c) {
  d <- get_data(c)
  A1 <- legacy(d, c)
  set.seed(c$seed)
  formula <- if (c$family == "binary") cbind(r, n-r) ~ 1 | study else cbind(y, se) ~ 1 | study
  fit_args <- list(formula = formula, data = d,
    family = if (c$family == "binary") binomial else gaussian,
    tau.dist = "HalfNormal", tau.prior = cbind(0, c$priors$tau$scale),
    beta.prior = cbind(c$priors$beta$mean, c$priors$beta$sd),
    cores = 1L)
  # PREREG amendment A2 (2026-10-31): RBesT 1.12-0 gMAP has no `seed` argument; rstan's seed is drawn
  # from R's RNG, so set.seed(c$seed) above (seed = 36000 + index) fixes the run. Verified by API probe.
  # Only the package crohn example uses sample-size weights; grid/probes do not.
  if (c$family == "continuous" && c$source == "2a" && "n" %in% names(d))
    fit_args$weights <- d$n
  fit <- do.call(RBesT::gMAP, fit_args)
  # RBesT 1.12-0 stores post-warmup draws as a posterior draws_array (fit$fit is NULL; no stanfit).
  draws <- gmap_draws(fit)
  stopifnot(dim(draws)[1] == retained, dim(draws)[2] == getOption("RBesT.MC.chains"))
  beta <- parameter(draws, "beta")
  tau <- parameter(draws, "tau")
  stopifnot(all(tau >= 0))
  available <- dimnames(draws)[[3]]
  has_parameter <- function(name) any(available %in%
    c(name, paste0(name, "[1]"), paste0(name, "[1,1]")))
  # theta_pred is on the link scale; prefer RBesT's response-scale draw.
  predictive_parameters <- available[grepl("^theta(_resp)?_pred($|\\[)", available)]
  if (has_parameter("theta_resp_pred")) {
    predictive <- parameter(draws, "theta_resp_pred")
    predictive_source <- "stan theta_resp_pred"
  } else if (has_parameter("theta_pred")) {
    predictive <- parameter(draws, "theta_pred")
    if (c$family == "binary") predictive <- plogis(predictive)
    predictive_source <- "stan theta_pred [+plogis]"
  } else {
    assert_finite(list(beta = beta, tau = tau), "predictive inputs")
    set.seed(c$seed)
    predictive <- matrix(rnorm(length(beta), mean = as.vector(beta),
      sd = as.vector(tau)), nrow = nrow(beta), ncol = ncol(beta))
    if (c$family == "binary") predictive <- plogis(predictive)
    predictive_source <- "rnorm(beta,tau) [+plogis]"
  }
  assert_finite(predictive, "predictive draws")
  stopifnot(identical(dim(predictive), dim(beta)))
  if (c$family == "binary") stopifnot(all(predictive >= 0 & predictive <= 1))
  rhat <- list(beta = posterior::rhat(beta), tau = posterior::rhat(tau),
    predictive = posterior::rhat(predictive))
  diag <- unclass(fit$draws_diag)
  if (!"divergent__" %in% dimnames(diag)[[3]] || dim(diag)[2] != ncol(beta)) stop("Missing divergent__ diagnostics")
  divergences <- vapply(seq_len(dim(diag)[2]), function(j) sum(diag[, j, "divergent__"]), 0.0)
  diagnostics <- list(rhat = rhat, divergences = sum(divergences), divergences_by_chain = divergences,
    retained_per_chain = nrow(beta), chains = ncol(beta),
    predictive_source = predictive_source, predictive_parameters = predictive_parameters)
  B1 <- list(predictive = list(mean = stat(predictive, "mean"), sd = stat(predictive, "sd"),
      q2.5 = stat(predictive, "quantile", 0.025), q50 = stat(predictive, "quantile", 0.5),
      q97.5 = stat(predictive, "quantile", 0.975)),
    tau = list(mean = stat(tau, "mean"), median = stat(tau, "quantile", 0.5)),
    beta = list(mean = stat(beta, "mean"), sd = stat(beta, "sd")))
  oracle_ok <- all(is.finite(unlist(rhat))) && all(unlist(rhat) <= 1.01) && sum(divergences) == 0
  diagnostics$oracle_ok <- oracle_ok
  # Smoke exercises the full API even if its deliberately short chain misses Rhat.
  # It is never validation evidence; full runs retain the convergence gate.
  if (!oracle_ok && !smoke_mode) return(list(id = c$id, status = "ORACLE_FAILURE", configuration_sha256 = c$sha256,
    data = d, data_derivation = attr(d, "data_derivation"),
    predictive_source = predictive_source, A1 = A1, diagnostics = diagnostics, B1 = B1, error = "Divergences or non-finite/Rhat > 1.01; no retry"))
  mix <- RBesT::automixfit(fit)
  if (c$family == "continuous") {
    # Explicit unit-information sigma for all subsequent normal-mixture operations.
    RBesT::sigma(mix) <- c$sigma
  }
  ms <- mixture_summary(mix)
  grid <- if (c$family == "binary") seq(0.025, 0.975, length.out = 21L) else
    seq(ms$mean - 3*ms$sd, ms$mean + 3*ms$sd, length.out = 21L)
  robust <- lapply(nums(c$robust_weights), function(w) {
    robust_args <- list(mix, weight = w, mean = if (c$family == "binary") 0.5 else ms$mean)
    if (c$family == "continuous") robust_args$sigma <- c$sigma
    robust_mix <- do.call(RBesT::robustify, robust_args)
    list(weight = w, result = evaluate_mix(robust_mix, c, grid, ms$mean))
  })
  result <- list(id = c$id, status = "OK", configuration_sha256 = c$sha256, seed = c$seed,
    data = d, data_derivation = attr(d, "data_derivation"),
    predictive_source = predictive_source, smoke_only = smoke_mode,
    priors = c$priors, sigma = if (c$family == "continuous") RBesT::sigma(mix) else NULL,
    diagnostics = diagnostics, B1 = B1,
    automixfit = components(mix, c), A1 = A1,
    A2 = list(MAP = evaluate_mix(mix, c, grid, ms$mean), robust = robust))
  assert_finite(result, c$id)
  result
}
failures <- character()
for (index in seq_along(configs)) {
  config <- configs[[index]]
  stopifnot(config$index == index, config$seed == 36000L + index)
  t0 <- proc.time()[["elapsed"]]
  warnings <- character()
  result <- tryCatch(withCallingHandlers(run_one(config), warning = function(w) {
      warnings <<- c(warnings, conditionMessage(w)) # retain normal R warning reporting too
    }), error = function(e) list(id = config$id, status = "ORACLE_FAILURE",
      configuration_sha256 = config$sha256, error = conditionMessage(e)))
  result$warnings <- warnings
  result$runtime_seconds <- proc.time()[["elapsed"]] - t0
  write_json(result, file.path(outdir, paste0(config$id, ".json")))
  if (result$status != "OK") failures <- c(failures, config$id)
  cat(sprintf("%s %s %.3fs%s\n", config$id, result$status, result$runtime_seconds,
    if (!is.null(result$error)) paste0(" ", result$error) else ""))
  flush.console()
}
cat(sprintf("TOTAL %d/%d OK; runtime %.3fs\n", length(configs)-length(failures), length(configs),
            proc.time()[["elapsed"]] - started))
if (length(failures)) stop("ORACLE failures (no reruns): ", paste(failures, collapse = ", "))
