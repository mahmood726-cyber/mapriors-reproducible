# Manager only: Rscript --no-environ validation/R/oracle_smoke.R
# API evidence only: AS plus two Crohn fits, each 1 chain / 500 warmup / 1500 iter.
# Never interpret this short smoke as convergence or scientific validation.
main <- function() {
  args <- commandArgs(trailingOnly = FALSE)
  script <- sub("^--file=", "", args[grepl("^--file=", args)])
  stopifnot(length(script) == 1L)
  root <- normalizePath(file.path(dirname(script), ".."), mustWork = TRUE)
  lane <- if (basename(root) == "validation") dirname(root) else root
  .libPaths(c(file.path(lane, "Rlib"), .libPaths()))
  stopifnot(requireNamespace("RBesT", quietly = TRUE), requireNamespace("jsonlite", quietly = TRUE))
  evidence <- file.path(root, "evidence")
  dir.create(evidence, recursive = TRUE, showWarnings = FALSE)
  old <- options(digits = 17, width = 160)
  on.exit(options(old), add = TRUE)
  log <- character()
  errors <- list()
  record <- function(label, value) {
    lines <- c(paste0("\n=== ", label, " ==="), capture.output(print(value, digits = 17)))
    cat(paste(lines, collapse = "\n"), "\n")
    log <<- c(log, lines)
    value
  }
  probe <- function(label, expr) {
    value <- tryCatch(force(expr), error = function(e) {
      errors[[label]] <<- conditionMessage(e)
      list(error = conditionMessage(e))
    })
    record(label, value)
  }
  ns <- asNamespace("RBesT")
  gmap <- RBesT::gMAP
  body_lines <- deparse(body(gmap), width.cutoff = 120L)
  api <- list(formals = capture.output(dput(formals(gmap))),
    MC_lines = grep("RBesT.MC", c(deparse(formals(gmap)), body_lines), value = TRUE, fixed = TRUE),
    weights_lines = grep("weights", body_lines, value = TRUE, fixed = TRUE),
    forwarding_lines = grep("seed|cores|sampling|\\.\\.\\.", body_lines, value = TRUE))
  api$MC_names <- unique(unlist(regmatches(api$MC_lines,
    gregexpr("RBesT\\.MC[.][A-Za-z0-9_.]+", api$MC_lines))))
  api$argument_routes <- setNames(lapply(c("seed", "cores"), function(n)
    if (n %in% names(formals(gmap))) "formal" else if ("..." %in% names(formals(gmap)))
      "via ...; inspect forwarding lines and actual stan_args below for consumption" else "unsupported"), c("seed", "cores"))
  api$gMAP_body <- body_lines
  record("RBesT::gMAP formals, MC options, forwarding and weights", api)
  api$methods <- list()
  for (generic in c("ess", "robustify", "postmix", "summary")) for (cls in c("betaMix", "normMix")) {
    key <- paste(generic, cls, sep = ".")
    api$methods[[key]] <- probe(paste0("RBesT::: ", key),
      deparse(getS3method(generic, cls, envir = ns), width.cutoff = 120L))
  }
  captured <- new.env(parent = emptyenv())
  trace("gMAP", where = ns, print = FALSE,
    exit = substitute(assign("fit", returnValue(), envir = CAPTURE), list(CAPTURE = captured)))
  on.exit(untrace("gMAP", where = ns), add = TRUE)
  env <- new.env(parent = globalenv())
  env$oracle_smoke_mode <- TRUE
  as_run <- probe("AS reference smoke", {
    source(file.path(dirname(script), "reference.R"), local = env)
    list(status = "OK", output_directory = env$outdir, result = env$result)
  })
  inspect_fit <- function(fit) {
    # RBesT 1.12-0: draws_array in fit$draws, no stanfit (2026-10-31 adaptation).
    draws <- env$gmap_draws(fit)
    list(class = class(fit), names = names(fit), fit_slot_class = if (!is.null(fit$fit)) class(fit$fit) else NULL,
      stanfit_count = 0L, extract_dim = dim(draws), parameter_names = dimnames(draws)[[3]],
      metadata_mcmc = fit$metadata_mcmc, backend = fit$backend)
  }
  as_fit <- probe("AS fit structure and actual sampling arguments", inspect_fit(captured$fit))
  schemas <- setNames(lapply(c("AS", "colitis", "transplant", "crohn"), function(n) probe(paste("data", n), {
    d <- new.env(parent = baseenv())
    utils::data(list = n, package = "RBesT", envir = d)
    x <- get(n, envir = d, inherits = FALSE)
    list(names = names(x), nrow = nrow(x))
  })), c("AS", "colitis", "transplant", "crohn"))
  options(RBesT.MC.chains = 1L, RBesT.MC.warmup = 500L, RBesT.MC.iter = 1500L, RBesT.MC.thin = 1L)
  crohn <- setNames(lapply(c(TRUE, FALSE), function(weighted) probe(paste("crohn weights", weighted), {
    config <- Filter(function(c) identical(c$id, "crohn"), env$manifest$configurations)[[1]]
    d <- env$get_data(config)
    set.seed(config$seed)
    a <- list(formula = cbind(y, se) ~ 1 | study, data = d, family = gaussian,
      tau.dist = "HalfNormal", tau.prior = cbind(0, config$priors$tau$scale),
      beta.prior = cbind(config$priors$beta$mean, config$priors$beta$sd), cores = 1L)
    if (weighted) a$weights <- d$n
    fit <- do.call(RBesT::gMAP, a)
    info <- inspect_fit(fit)
    stopifnot(info$extract_dim[1] == 1000L, info$extract_dim[2] == 1L)
    draws <- env$gmap_draws(fit)
    summary_draw <- function(x) list(mean = mean(x), sd = sd(as.vector(x)))
    pred_names <- info$parameter_names[grepl("^theta(_resp)?_pred($|\\[)", info$parameter_names)]
    pred <- if (any(grepl("^theta_resp_pred", pred_names))) "theta_resp_pred" else "theta_pred"
    list(weights = if (weighted) d$n else NULL, data = d, seed = config$seed, fit = info,
      beta = summary_draw(env$parameter(draws, "beta")), tau = summary_draw(env$parameter(draws, "tau")),
      predictive_parameter = pred, predictive = summary_draw(env$parameter(draws, pred)))
  })), c("with_weights", "without_weights"))
  parts <- function(m) lapply(seq_len(ncol(m)), function(j)
    as.list(setNames(as.numeric(m[, j]), rownames(m))))
  beta <- function(...) RBesT::mixbeta(..., param = "ab")
  normal <- function(...) {
    m <- RBesT::mixnorm(..., param = "ms")
    RBesT::sigma(m) <- 2
    m
  }
  checks <- list()
  put <- function(key, expr) checks[[key]] <<- probe(key, expr)
  put("beta_post", parts(RBesT::postmix(beta(c(1, 2, 3)), r = 12, n = 40)))
  put("normal_post", parts(RBesT::postmix(normal(c(1, 0, 1)), m = 1, n = 4, sigma = 2)))
  put("beta_moment", as.numeric(RBesT::ess(beta(c(1, 2, 3)), method = "moment")))
  put("normal_moment", as.numeric(RBesT::ess(normal(c(1, 0, 1)), method = "moment", sigma = 2)))
  put("beta_post_moment", as.numeric(RBesT::ess(RBesT::postmix(beta(c(1, 2, 3)), r = 12, n = 40), method = "moment")))
  put("normal_post_moment", as.numeric(RBesT::ess(RBesT::postmix(normal(c(1, 0, 1)), m = 1, n = 4, sigma = 2), method = "moment", sigma = 2)))
  put("beta_robust", parts(RBesT::robustify(beta(c(1, 10, 30)), weight = .2, mean = .5)))
  put("normal_robust", parts(RBesT::robustify(normal(c(1, 0, 1)), weight = .2, mean = 0, sigma = 2)))
  for (key in c("beta_single", "beta_mixture", "normal_single", "normal_mixture")) {
    m <- probe(paste(key, "construct"), switch(key,
      beta_single = beta(c(1, 10, 30)), beta_mixture = beta(c(.7, 10, 30), c(.3, 3, 3)),
      normal_single = normal(c(1, 0, 1)), normal_mixture = normal(c(.8, 0, 1), c(.2, 1, 3))))
    for (method in c("morita", "elir")) put(paste(key, method, sep = "_"),
      as.numeric(do.call(RBesT::ess, c(list(m, method = method), if (grepl("normal", key)) list(sigma = 2) else list()))))
    put(paste0(key, "_quantiles"), as.numeric(RBesT::qmix(m, c(.025, .5, .975))))
    put(paste0(key, "_summary"), env$mixture_summary(m))
    probe(paste(key, "class/summary/sigma"), list(class = class(m), rows = rownames(m),
      summary = capture.output(str(summary(m))), sigma = if (grepl("normal", key)) RBesT::sigma(m) else NULL))
  }
  packages <- c("RBesT", "rstan", "StanHeaders", "posterior", "rstantools", "RcppParallel", "BH", "jsonlite", "metafor")
  provenance <- list(RNGkind = RNGkind(), sessionInfo = capture.output(sessionInfo()), libPaths = .libPaths(),
    packages = setNames(lapply(packages, function(p) probe(paste("version", p),
      list(version = packageDescription(p)$Version, path = find.package(p)))), packages))
  record("provenance", provenance)
  result <- list(schema_version = 1L, smoke_only = TRUE, api = api, AS = as_run, AS_fit = as_fit,
    crohn = crohn, schemas = schemas, checks = checks, provenance = provenance, errors = errors)
  writeLines(log, file.path(evidence, "R_smoke_api.txt"), useBytes = TRUE)
  jsonlite::write_json(result, file.path(evidence, "R_smoke_api.json"), auto_unbox = TRUE,
    pretty = TRUE, digits = NA, null = "null", na = "null")
  cat("Smoke evidence:", evidence, "\n")
  if (length(errors)) stop("Smoke recorded ", length(errors), " API errors; inspect evidence before full run")
}
main()
