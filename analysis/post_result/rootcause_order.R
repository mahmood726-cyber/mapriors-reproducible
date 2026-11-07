# Root-cause instrument for cont_k10_m5_s0.0 (7 Nov 2026). Not the gate. Rscript x1.R <tables_dir> <outdir> <id> <stage>
.libPaths(c(Sys.getenv("MAPRIORS_RLIB", "Rlib"), .libPaths()))
suppressMessages({library(RBesT); library(jsonlite)})
a <- commandArgs(TRUE); tdir <- a[1]; odir <- a[2]; id <- a[3]; stage <- a[4]
tb <- fromJSON(file.path(tdir, paste0(id, ".json"))); sigma <- tb$sigma; N <- 80000L
keep <- c(TRUE, diff(tb$cdf) > 0); x <- tb$x[keep]; p <- tb$cdf[keep]
inv <- splinefun(p, x, method = "monoH.FC"); u <- (seq_len(N) - 0.5) / N; draws <- inv(pmin(pmax(u, min(p)), max(p)))
rob <- function(mix) { mm <- summary(mix)[["mean"]]; r <- suppressMessages(robustify(mix, weight = 0.2, mean = mm, sigma = sigma)); suppressWarnings(as.numeric(ess(r, "morita", sigma = sigma))) }
wr <- function(v, f) writeLines(sprintf("%.17g", v), f)
if (stage == "draws") {
  for (s in 1:2) { set.seed(s); d <- sample(draws); wr(d, file.path(odir, sprintf("e2draws_%d_%s.txt", s, id))) }
  wr(draws, file.path(odir, sprintf("e2sorted_%s.txt", id)))
  cat("wrote\n")
} else {
  fits <- list(page = scan(file.path(odir, paste0("pagedraws_", id, ".txt")), quiet = TRUE))
  for (s in 1:2) fits[[paste0("e2_", s)]] <- scan(file.path(odir, sprintf("e2draws_%d_%s.txt", s, id)), quiet = TRUE)
  out <- list()
  for (nm in names(fits)) {
    d <- fits[[nm]]; cand <- list()
    for (Nc in 1:4) { t0 <- proc.time()[[3]]; m <- suppressWarnings(mixfit(d, type = "norm", Nc = Nc)); sigma(m) <- sigma
      cand[[Nc]] <- list(K = Nc, lli = attr(m, "lli"), iter = length(attr(m, "traceLli")) - 1, comps = lapply(seq_len(ncol(m)), function(j) as.list(m[, j])))
      cat(nm, "Nc", Nc, "lli", sprintf("%.6f", attr(m, "lli")), "iter", cand[[Nc]]$iter, paste(apply(m, 2, function(v) paste0("[", paste(sprintf("%.6f", v), collapse = ","), "]")), collapse = " "), round(proc.time()[[3]] - t0), "s\n") }
    mx <- suppressWarnings(suppressMessages(automixfit(d, type = "norm"))); sigma(mx) <- sigma
    e <- rob(mx); cat(nm, "automixfit K", ncol(mx), "ESS", sprintf("%.6f", e), "\n")
    out[[nm]] <- list(cand = cand, K = ncol(mx), ess = e)
  }
  write_json(out, file.path(odir, paste0("x1_R_", id, ".json")), auto_unbox = TRUE, digits = NA, pretty = TRUE)
}
cat("R", R.version.string, "RBesT", as.character(packageVersion("RBesT")), "\n")
