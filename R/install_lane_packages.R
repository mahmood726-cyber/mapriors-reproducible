# Manager only; this installer requires network access. Codex must not run it.
# Rscript --no-environ R/install_lane_packages.R
args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grepl("^--file=", args)])
stopifnot(length(script) == 1L, .Platform$OS.type == "windows",
          as.character(getRversion()) == "4.6.0")
lane <- normalizePath(file.path(dirname(script), ".."), mustWork = TRUE)
lib <- file.path(lane, "Rlib")
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
lib <- normalizePath(lib, mustWork = TRUE)
site_libs <- .libPaths()
site_libs <- site_libs[normalizePath(site_libs, mustWork = TRUE) != lib]
pins <- c(RBesT = "1.12-0", metafor = "5.2-1", jsonlite = "2.0.0")
version_at <- function(pkg, library) {
  desc <- file.path(library, pkg, "DESCRIPTION")
  if (!file.exists(desc)) return(NA_character_)
  unname(read.dcf(desc, fields = "Version")[1, 1])
}
# Use a matching site copy only when no lane-local copy shadows it.
# A stale local copy must be replaced: future sessions put Rlib first.
selected <- setNames(rep(lib, length(pins)), names(pins))
for (pkg in c("metafor", "jsonlite")) {
  matches <- site_libs[vapply(site_libs, function(path)
    identical(version_at(pkg, path), unname(pins[[pkg]])), logical(1))]
  if (length(matches) && is.na(version_at(pkg, lib))) selected[[pkg]] <- matches[[1]]
}
.libPaths(c(lib, site_libs))
# CRAN's current Windows binary must match the pin: never silently accept drift.
to_install <- names(selected)[vapply(names(selected), function(pkg)
  !identical(version_at(pkg, selected[[pkg]]), unname(pins[[pkg]])), logical(1))]
available <- available.packages(repos = "https://cloud.r-project.org", type = "win.binary")
for (pkg in to_install) {
  if (!pkg %in% rownames(available) ||
      !identical(unname(available[pkg, "Version"]), unname(pins[[pkg]])))
    stop("Pinned Windows binary unavailable: ", pkg, " ", pins[[pkg]])
}
to_install <- unique(c(to_install, "posterior"))
install.packages(to_install, lib = lib, repos = "https://cloud.r-project.org",
  type = "win.binary", dependencies = c("Depends", "Imports", "LinkingTo"))
for (pkg in names(pins)) {
  stopifnot(identical(version_at(pkg, selected[[pkg]]), unname(pins[[pkg]])))
  loadNamespace(pkg, lib.loc = selected[[pkg]])
  # 2026-10-31 fix: compare normalised paths (namespace path uses "/", find.package mixes "\" and "/").
  stopifnot(identical(normalizePath(getNamespaceInfo(asNamespace(pkg), "path"), winslash = "/"),
                     normalizePath(find.package(pkg, lib.loc = selected[[pkg]]), winslash = "/")))
}
stopifnot(requireNamespace("posterior", quietly = TRUE))
cat("posterior version:", packageDescription("posterior")$Version, "\n")
# Inventory all visible libraries (including duplicates), not just the three pins.
installed <- as.data.frame(installed.packages(lib.loc = .libPaths())[,
  c("Package", "Version", "LibPath"), drop = FALSE], stringsAsFactors = FALSE)
installed <- installed[order(installed$Package, installed$LibPath), ]
evidence <- file.path(lane, "evidence")
dir.create(evidence, recursive = TRUE, showWarnings = FALSE)
write.table(installed, file.path(evidence, "Rlib_versions.txt"),
            sep = "\t", quote = FALSE, row.names = FALSE)
print(installed, row.names = FALSE, max = nrow(installed) * ncol(installed))
