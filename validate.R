# One command from the archive root: Rscript --no-environ validate.R [--rerun-app]
# No installation/network; fresh MCMC, strict pins, exact scientific equality.
stopifnot(as.character(getRversion()) == "4.6.0")
.libPaths(c(file.path(getwd(), "Rlib"), .libPaths()))
if (!requireNamespace("jsonlite", quietly = TRUE) ||
    !identical(packageDescription("jsonlite")$Version, "2.0.0")) stop("jsonlite version mismatch")
pins <- jsonlite::fromJSON("R/versions.json", simplifyVector = FALSE)
stopifnot(identical(pins$R, "4.6.0"))
fixed <- list(RBesT = "1.12-0", metafor = "5.2-1", jsonlite = "2.0.0")
stopifnot(setequal(names(pins$packages), c(names(fixed), "rstan", "StanHeaders", "posterior")))
for (p in names(pins$packages)) {
 v <- pins$packages[[p]]
 if (!is.character(v) || length(v) != 1L || !nzchar(v) || v == "TO_FILL") stop("Unfilled package pin: ", p)
 if (p %in% names(fixed) && !identical(v, fixed[[p]])) stop("Binding version mismatch: ", p)
 if (!requireNamespace(p, quietly = TRUE) || !identical(packageDescription(p)$Version, v)) stop("Package version mismatch: ", p)
 cat(p, v, "\n")
}
python <- Sys.getenv("PYTHON", unset = "python")
node <- Sys.getenv("NODE", unset = "node")
run <- function(exe, args) {
 code <- system2(exe, vapply(args, shQuote, ""))
 if (!identical(as.integer(code), 0L)) stop("Command failed: ", exe, " ", paste(args, collapse = " "), " exit ", code)
}
run(node, "--version")
# Includes SHA-256 inventory, patch replay and TO_FILL checks before any sampling.
run(python, c("-B", "analysis/verify_archive.py"))
work <- ".validate-work"
if (file.exists(work)) stop("Existing .validate-work refused; move it aside before rerunning")
if (!dir.create(work)) stop("Cannot create fresh validation workspace")
Sys.setenv(MAPRIORS_REFERENCE_OUT = file.path(normalizePath(work), "reference"))
rscript <- file.path(R.home("bin"), if (.Platform$OS.type == "windows") "Rscript.exe" else "Rscript")
# 2026-10-31: reference.R exits 1 by design when any configuration is an ORACLE_FAILURE (the archived run has 3).
# Accept exit 0 or 1 here; run_checks.py then requires every fresh status and value to equal the archived ones.
ref_code <- system2(rscript, vapply(c("--no-environ", "R/reference.R"), shQuote, ""))
if (!as.integer(ref_code) %in% c(0L, 1L)) stop("Command failed: R/reference.R exit ", ref_code)
cat("R/reference.R exit", ref_code, "(1 = oracle failures present; checked against the archive below)\n")
extra <- if ("--rerun-app" %in% commandArgs(trailingOnly = TRUE)) "--rerun-app" else character()
run(python, c("-B", "analysis/run_checks.py", work, extra))
