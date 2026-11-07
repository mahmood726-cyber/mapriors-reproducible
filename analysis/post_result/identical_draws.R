# RBesT on the page's exact draws in the page's order (7 Nov 2026, post hoc, not the gate). Rscript x2.R <outdir>
.libPaths(c(Sys.getenv("MAPRIORS_RLIB", "Rlib"), .libPaths()))
suppressMessages({library(RBesT); library(jsonlite)})
odir <- commandArgs(TRUE)[1]; J <- fromJSON(file.path(odir, "x2_node.json"), simplifyVector = FALSE); out <- list()
for (id in names(J)) { b <- isTRUE(J[[id]]$binary); s <- J[[id]]$sigma; ty <- if (b) "beta" else "norm"
  d <- scan(file.path(odir, paste0("pagedraws_", id, ".txt")), quiet = TRUE); cand <- list()
  for (Nc in 1:4) { t0 <- proc.time()[[3]]; m <- suppressWarnings(mixfit(d, type = ty, Nc = Nc)); cand[[Nc]] <- list(K = Nc, lli = attr(m, "lli"), iter = length(attr(m, "traceLli")) - 1)
    cat(id, "Nc", Nc, "lli", sprintf("%.6f", attr(m, "lli")), "iter", cand[[Nc]]$iter, round(proc.time()[[3]] - t0), "s\n") }
  mx <- suppressWarnings(suppressMessages(automixfit(d, type = ty)))
  if (b) { r <- robustify(mx, weight = 0.2, mean = 0.5); e <- suppressWarnings(as.numeric(ess(r, "morita"))) }
  else { sigma(mx) <- s; mm <- summary(mx)[["mean"]]; r <- suppressMessages(robustify(mx, weight = 0.2, mean = mm, sigma = s)); e <- suppressWarnings(as.numeric(ess(r, "morita", sigma = s))) }
  cat(id, "automixfit K", ncol(mx), "ESS", sprintf("%.6f", e), "page", sprintf("%.6f", J[[id]]$ess), "\n"); out[[id]] <- list(cand = cand, K = ncol(mx), ess = e, page_ess = J[[id]]$ess, page_cand = J[[id]]$cand)
  write_json(out, file.path(odir, "x2_R.json"), auto_unbox = TRUE, digits = NA, pretty = TRUE) }
cat("R", R.version.string, "RBesT", as.character(packageVersion("RBesT")), "\n")
