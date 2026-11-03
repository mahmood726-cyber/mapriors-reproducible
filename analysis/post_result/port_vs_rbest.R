# Evidence for PREREG A8: RBesT 1.12-0 EM_msmm start and mixfit(type = "norm") per Nc on a draw file written by the page's port.
.libPaths(c("C:/Users/User/lanes/p36-mapriors/Rlib", .libPaths()))
suppressMessages(library(RBesT)); a <- commandArgs(TRUE); x <- scan(a[1], quiet = TRUE); ns <- asNamespace("RBesT")
cat("draws", length(x), "file", basename(a[1]), "\n")
for (Nc in 1:4) {
  ini <- ns$EM_msmm(x, Nc, Ninit = 50, verbose = FALSE, Niter.max = 250, tol = 0.1)
  cat("R msmm Nc", Nc, "p", sprintf("%.6f", ini$p), "mu", sprintf("%.6f", ini$center), "sd", sprintf("%.6f", sqrt(as.vector(ini$cov))), "niter", ini$niter, "\n")
  m <- suppressWarnings(mixfit(x, type = "norm", Nc = Nc))
  cat("R Nc", Nc, "lli", sprintf("%.6f", attr(m, "lli")), "EM iterations", length(attr(m, "traceLli")) - 1, paste(apply(m, 2, function(v) paste0("[", paste(sprintf("%.6f", v), collapse = ","), "]")), collapse = " "), "\n")
}
