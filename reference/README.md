# Reference run record (RBesT 1.12-0 oracle)

- Command: `Rscript --no-environ validation/R/reference.R` (lane copy; archive copy `R/reference.R` is identical apart from paths).
- Machine: node baseimage (Windows, R 4.6.0), 2026-10-31 10:36:20 to 11:29:12 local time; R runtime 3171.07 s (TOTAL line).
- Pins (session.json): R 4.6.0; RBesT 1.12-0; metafor 5.2-1; jsonlite 2.0.0; rstan 2.32.7; StanHeaders 2.39.1; posterior 1.7.0.
- MCMC: 4 chains, warmup 2000, 22000 total iterations per chain (20000 retained), thin 1, cores 1;
  per-configuration seed `set.seed(36000 + index)` immediately before `gMAP()` (PREREG amendment A2).
- Result: 82/85 configurations OK. 3 ORACLE_FAILURE (divergent transitions, no rerun, per PREREG section 1):
  cont_k1_m5_s1.0 (2 divergences), cont_k2_m5_s0.0 (2 divergences), P5 (4 divergences).
  Their JSON files keep the diagnostics and B1 values but are excluded by the gate as reference failures.
- The 85 JSON files and session.json here are the unedited output of that run.
