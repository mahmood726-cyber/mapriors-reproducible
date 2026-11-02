# Third independent high-precision computation (Rmpfr / GNU MPFR, 128-bit) for failing A2 quantile / Morita / ELIR checks.
# Post-hoc analysis (amendment A4). Independent of the page (JS doubles), of RBesT (R doubles) and of the mpmath arbiter
# (Python): own beta CDF (continued fraction, modified Lentz), own root finder (safeguarded Newton), own mode search
# (double grid + MPFR Newton), own quadrature (Rmpfr::integrateR Romberg on panels; logit tails via e = +/-exp(v)).
# The quantity DEFINITIONS are RBesT 1.12-0's (ess.betaMix / ess.normMix source, s = 100).
# Rscript third.R <archive_root> <cases.json> <out.json>
.libPaths(c("C:/Users/User/lanes/p36-mapriors/Rlib", .libPaths()))
suppressMessages({library(Rmpfr); library(jsonlite)})
a <- commandArgs(TRUE); root <- a[1]; cases <- fromJSON(a[2], simplifyVector = FALSE); outp <- a[3]
P <- 128L
M <- function(x) mpfr(x, P)
ER <- .mpfr_erange(c("min.emin", "max.emax")); invisible(.mpfr_erange_set("Emin", ER[[1]])); invisible(.mpfr_erange_set("Emax", ER[[2]]))
lbeta_m <- function(a, b) lgamma(a) + lgamma(b) - lgamma(a + b)
betacf <- function(a, b, x) {
  tiny <- M("1e-3000"); one <- M(1); qab <- a + b; qap <- a + 1; qam <- a - 1
  cc <- one; d <- one - qab * x / qap; if (abs(d) < tiny) d <- tiny; d <- 1 / d; h <- d
  for (m in 1:50000) {
    m2 <- 2 * m; aa <- m * (b - m) * x / ((qam + m2) * (a + m2))
    d <- one + aa * d; if (abs(d) < tiny) d <- tiny; cc <- one + aa / cc; if (abs(cc) < tiny) cc <- tiny; d <- 1 / d; h <- h * d * cc
    aa <- -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
    d <- one + aa * d; if (abs(d) < tiny) d <- tiny; cc <- one + aa / cc; if (abs(cc) < tiny) cc <- tiny; d <- 1 / d
    del <- d * cc; h <- h * del; if (abs(del - 1) < M("1e-30")) return(h)
  }
  stop("betacf did not converge")
}
pbeta_m <- function(x, a, b) {
  if (x <= 0) return(M(0)); if (x >= 1) return(M(1))
  if (x > (a + 1) / (a + b + 2)) return(1 - pbeta_m(1 - x, b, a))
  exp(a * log(x) + b * log1p(-x) - lbeta_m(a, b)) / a * betacf(a, b, x)
}
mixcomps <- function(m) lapply(m$components, function(c) list(w = M(c$w), p1 = M(if (!is.null(c$a)) c$a else c$m), p2 = M(if (!is.null(c$b)) c$b else c$s)))
cdf <- function(fam, C, x) { s <- M(0); for (c in C) s <- s + c$w * (if (fam == "beta") pbeta_m(x, c$p1, c$p2) else pnorm((x - c$p1) / c$p2)); s }
dens <- function(fam, C, x) { s <- M(0); for (c in C) s <- s + c$w * (if (fam == "beta") exp((c$p1 - 1) * log(x) + (c$p2 - 1) * log1p(-x) - lbeta_m(c$p1, c$p2)) else exp(-((x - c$p1) / c$p2)^2 / 2) / (c$p2 * sqrt(2 * Const("pi", P)))); s }
quant <- function(fam, C, p, start) {
  p <- M(p); x <- M(start)
  lo <- if (fam == "beta") M(0) else M(-1e300); hi <- if (fam == "beta") M(1) else M(1e300)
  for (i in 1:300) {
    Fx <- cdf(fam, C, x) - p; if (Fx > 0) hi <- x else lo <- x
    if (Fx == 0) return(x)
    xn <- x - Fx / dens(fam, C, x)
    if (abs(xn - x) < M("1e-30") * max(M(1), abs(x))) return(xn)   # converged Newton step (tested before the bracket fallback)
    if (!(xn > lo && xn < hi)) xn <- (lo + hi) / 2
    x <- xn
  }
  stop("quantile did not converge")
}
scoreinfo <- function(fam, C, x) {  # vectorised over x (MPFR vector)
  lt <- lapply(C, function(c) if (fam == "beta") log(c$w) + (c$p1 - 1) * log(x) + (c$p2 - 1) * log1p(-x) - lbeta_m(c$p1, c$p2) else log(c$w) - ((x - c$p1) / c$p2)^2 / 2 - log(c$p2))
  mx <- lt[[1]]; for (v in lt) mx <- pmax(mx, v)
  r <- lapply(lt, function(v) exp(v - mx)); Z <- r[[1]] * 0; for (v in r) Z <- Z + v
  G <- Z * 0; H <- Z * 0
  for (j in seq_along(C)) {
    c <- C[[j]]
    g <- if (fam == "beta") (c$p1 - 1) / x - (c$p2 - 1) / (1 - x) else -(x - c$p1) / c$p2^2
    h <- if (fam == "beta") -(c$p1 - 1) / x^2 - (c$p2 - 1) / (1 - x)^2 else -1 / c$p2^2 + x * 0
    G <- G + r[[j]] / Z * g; H <- H + r[[j]] / Z * (h + g^2)
  }
  list(G = G, I = G^2 - H, logf = mx + log(Z) - (if (fam == "beta") 0 else log(sqrt(2 * Const("pi", P)))))
}
mode_m <- function(fam, C) {
  cd <- lapply(C, function(c) c(as.numeric(c$w), as.numeric(c$p1), as.numeric(c$p2)))
  if (fam == "beta") xs <- plogis(seq(-40, 40, length.out = 400001)) else {
    lo <- min(sapply(cd, function(v) v[2] - 8 * v[3])); hi <- max(sapply(cd, function(v) v[2] + 8 * v[3])); xs <- seq(lo, hi, length.out = 400001) }
  xs <- xs[xs > 0 & xs < 1 | fam != "beta"]
  ld <- sapply(cd, function(v) log(v[1]) + (if (fam == "beta") dbeta(xs, v[2], v[3], log = TRUE) else dnorm(xs, v[2], v[3], log = TRUE)))
  if (is.matrix(ld)) ld <- apply(ld, 1, function(r) max(r) + log(sum(exp(r - max(r)))))
  x <- M(xs[which.max(ld)])
  for (i in 1:300) { s <- scoreinfo(fam, C, x); step <- s$G / s$I; x <- x + step; if (abs(step) < M("1e-34") * max(M(1), abs(x))) break }
  x
}
morita_m <- function(fam, C, sigma) {
  x <- mode_m(fam, C); I <- scoreinfo(fam, C, x)$I; s <- 100
  if (fam == "beta") {
    a0 <- x / s; b0 <- (1 - x) / s; i0 <- (a0 - 1) / x^2 + (b0 - 1) / (1 - x)^2
    pd0 <- M(0); for (c in C) pd0 <- pd0 + c$w * c$p2 / (c$p1 + c$p2)
    return(list(value = (I - i0) / (pd0 / (1 - x)^2 + (1 - pd0) / x^2), mode = x))
  }
  smax <- M(0); for (c in C) if (c$p2^2 > smax) smax <- c$p2^2
  list(value = (I - 1 / (s * smax)) * M(sigma)^2, mode = x)
}
# Adaptive Gauss-Legendre quadrature with MPFR integrand evaluation: on each panel compare the 30- and 61-node rules
# (nodes from Golub-Welsch in double precision, relative node error ~1e-16) and bisect the panel until they agree to
# 1e-15 (relative) + 1e-18 (absolute). Accuracy target is 9 orders below the preregistered ELIR tolerance (1e-6).
glnodes <- function(n) { k <- seq_len(n - 1); J <- matrix(0, n, n); J[cbind(k, k + 1)] <- k / sqrt(4 * k^2 - 1); J[cbind(k + 1, k)] <- k / sqrt(4 * k^2 - 1)
  e <- eigen(J, symmetric = TRUE); list(x = e$values, w = 2 * e$vectors[1, ]^2) }
GL1 <- glnodes(30); GL2 <- glnodes(61)
gl_rule <- function(f, lo, hi, g) { cm <- (lo + hi) / 2; d <- (hi - lo) / 2; sum(f(M(cm + d * g$x)) * M(d * g$w)) }
ts_int <- function(f, lo, hi, depth = 0) {
  a1 <- gl_rule(f, lo, hi, GL1); a2 <- gl_rule(f, lo, hi, GL2)
  if (abs(a2 - a1) <= M("1e-15") * abs(a2) + M("1e-18") || depth >= 30) {
    if (depth >= 30) warning("gl panel not converged at depth 30: [", lo, ", ", hi, "]")
    return(a2) }
  mid <- (lo + hi) / 2; ts_int(f, lo, mid, depth + 1) + ts_int(f, mid, hi, depth + 1)
}
Fbeta <- function(C) function(e) {  # integrand on the logit scale: f(p) I(p) (p q)^2, log-space, vectorised
  lp <- pmin(e, 0) - log1p(exp(-abs(e))); lq <- lp - e; p <- exp(lp); q <- exp(lq)
  lt <- lapply(C, function(c) log(c$w) + (c$p1 - 1) * lp + (c$p2 - 1) * lq - lbeta_m(c$p1, c$p2))
  mx <- lt[[1]]; for (v in lt) mx <- pmax(mx, v)
  r <- lapply(lt, function(v) exp(v - mx)); Z <- r[[1]] * 0; for (v in r) Z <- Z + v
  G <- Z * 0; H <- Z * 0
  for (j in seq_along(C)) { c <- C[[j]]; g <- (c$p1 - 1) * q - (c$p2 - 1) * p; h <- -(c$p1 - 1) * q^2 - (c$p2 - 1) * p^2; G <- G + r[[j]] * g; H <- H + r[[j]] * (h + g^2) }
  G <- G / Z; H <- H / Z; exp(mx) * Z * (G^2 - H)
}
elir_m <- function(fam, C, sigma) {
  if (fam == "beta") {
    F <- Fbeta(C)
    cen <- sapply(C, function(c) log(as.numeric(c$p1) / as.numeric(c$p2))); sc <- sapply(C, function(c) sqrt(1 / as.numeric(c$p1) + 1 / as.numeric(c$p2)))
    br <- sort(unique(c(seq(-50, 50, by = 5), unlist(lapply(seq_along(cen), function(j) cen[j] + c(-8, -4, -2, -1, 0, 1, 2, 4, 8) * sc[j])))))
    br <- br[br >= -50 & br <= 50]
    centre <- M(0); for (i in seq_len(length(br) - 1)) centre <- centre + ts_int(F, br[i], br[i + 1])
    vb <- sort(unique(c(log(50), log(745), seq(4, 46, by = 1))))
    tl <- M(0); tr <- M(0); bd <- M(0)
    for (i in seq_len(length(vb) - 1)) {
      l <- ts_int(function(v) F(-exp(v)) * exp(v), vb[i], vb[i + 1]); r <- ts_int(function(v) F(exp(v)) * exp(v), vb[i], vb[i + 1])
      tl <- tl + l; tr <- tr + r; if (vb[i] >= log(745) - 1e-12) bd <- bd + l + r
    }
    return(list(value = centre + tl + tr, beyond_double = bd))
  }
  F <- function(x) { si <- scoreinfo(fam, C, x); exp(si$logf) * si$I }
  cd <- lapply(C, function(c) as.numeric(c(c$p1, c$p2)))
  lo <- min(sapply(cd, function(v) v[1] - 40 * v[2])); hi <- max(sapply(cd, function(v) v[1] + 40 * v[2]))
  br <- sort(unique(c(lo, hi, unlist(lapply(cd, function(v) v[1] + c(-16, -8, -4, -2, -1, 0, 1, 2, 4, 8, 16) * v[2])))))
  br <- br[br >= lo & br <= hi]
  total <- M(0); for (i in seq_len(length(br) - 1)) total <- total + ts_int(F, br[i], br[i + 1])
  list(value = total * M(sigma)^2)
}
getmix <- function(ref, label) {
  if (label == "MAP") return(ref$A2$MAP$mixture)
  w <- as.numeric(sub("robust.", "", label, fixed = TRUE))
  for (x in ref$A2$robust) if (abs(x$weight - w) < 1e-12) return(x$result$mixture)
  stop("no robust ", w)
}
res <- list(); done <- list()
# resume: keep rows already computed in a previous (partial) output file
if (file.exists(outp)) { prev <- fromJSON(outp, simplifyVector = FALSE)$results; for (r in prev) done[[paste(r$config, r$quantity)]] <- r }
for (k in seq_along(cases)) {
  cs <- cases[[k]]; t0 <- proc.time()[["elapsed"]]
  key <- paste(cs$config, cs$quantity); if (!is.null(done[[key]])) { res[[k]] <- done[[key]]; next }
  m <- regmatches(cs$quantity, regexec("^A2[.](MAP|robust[.]0[.][0-9])[.](quantiles[.](q2[.]5|q50|q97[.]5)|ess[.](morita|elir))$", cs$quantity))[[1]]
  ref <- fromJSON(file.path(root, "reference", paste0(cs$config, ".json")), simplifyVector = FALSE)
  mx <- getmix(ref, m[2]); fam <- mx$family; C <- mixcomps(mx); sigma <- if (is.null(mx$sigma)) 1 else mx$sigma
  extra <- list()
  v <- tryCatch({
    if (nzchar(m[4])) { pr <- c(q2.5 = 0.025, q50 = 0.5, q97.5 = 0.975)[[m[4]]]; quant(fam, C, pr, (cs$app + cs$R) / 2) }
    else if (m[5] == "morita") { r <- morita_m(fam, C, sigma); extra$mode <- format(r$mode, digits = 25); r$value }
    else { r <- elir_m(fam, C, sigma); if (!is.null(r$beyond_double)) extra$elir_part_beyond_double_range <- as.numeric(r$beyond_double); r$value }
  }, error = function(e) { extra$error <<- conditionMessage(e); NULL })
  ind <- if (is.null(v)) NA_real_ else as.numeric(v)
  tol <- cs$tolerance
  cls <- if (is.na(ind)) "NO_THIRD_VALUE" else if (abs(cs$app - ind) <= tol && abs(cs$R - ind) > tol) "R_LESS_ACCURATE" else
    if (abs(cs$app - ind) > tol && abs(cs$R - ind) <= tol) "APP_DEFECT" else if (abs(cs$app - ind) > tol && abs(cs$R - ind) > tol) "NEITHER_WITHIN_TOL" else "BOTH_WITHIN_TOL"
  res[[k]] <- c(list(config = cs$config, quantity = cs$quantity, stratum = cs$stratum, app = cs$app, R = cs$R,
    mpmath = if (is.null(cs$independent)) NA else cs$independent, tolerance = tol, third = ind,
    third_digits = if (is.null(v)) NA else format(v, digits = 30), app_minus_third = cs$app - ind, R_minus_third = cs$R - ind,
    mpmath_minus_third = if (is.null(cs$independent)) NA else cs$independent - ind, class = cls,
    seconds = proc.time()[["elapsed"]] - t0), extra)
  cat(sprintf("%d/%d %s %s app=%.15g R=%.15g third=%.15g %s %.1fs\n", k, length(cases), cs$config, cs$quantity, cs$app, cs$R, ind, cls, res[[k]]$seconds)); flush.console()
  if (k %% 10 == 0) write_json(list(partial = TRUE, results = res), outp, auto_unbox = TRUE, digits = NA, pretty = TRUE)
}
write_json(list(R = R.version.string, Rmpfr = packageDescription("Rmpfr")$Version, gmp = packageDescription("gmp")$Version,
  mpfr = as.character(mpfrVersion()), precision_bits = P, n = length(res), results = res), outp, auto_unbox = TRUE, digits = NA, pretty = TRUE)
