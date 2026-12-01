# MAPriors reproducibility archive (paper 36)

RBesT is the reference implementation. This archive holds the full pinned R reference run of
2026-10-31 (baseimage, R 4.6.0, RBesT 1.12-0) and the gate results of three page versions against that reference
(pins of 25 Oct, 31 Oct and 3 Nov 2026; later analyses to 7 Nov are in PREREG A4-A11).
Release: cites allmeta v1.10.0, https://github.com/mahmood726-cyber/allmeta/releases/tag/v1.10.0; DOI 10.5281/zenodo.24515927. The validated page bytes are allmeta commit `9c764499f23a829d0db0dd75805edf244a5ae7de` (3 Nov 2026 pin), an ancestor of v1.10.0 and not byte-identical to v1.10.0; see the paper's refreeze trace (17 Nov 2026).

Scope A covers legacy REML against metafor (A1) and arithmetic on the identical
RBesT mixture (A2). Scope B covers posterior predictive, tau and beta summaries
(B1), and independently fitted mixture summaries and robust Morita ESS (B2).
The binding tolerances are in PREREG.md (unchanged since 2026-10-25). B1 uses absolute difference <=
4 * reference MCSE + 1e-6 * max(1, abs(reference)); this is a Monte Carlo
comparison, not exact MCMC/quadrature equality. A2 and B2 have distinct targets.

## Results (gate/*_summary.json, copied into expected/paper_values.json by analysis/build_expected.py)

| page version | scope A | scope B | total |
|---|---|---|---|
| original (MAPriors 85a66681) | 1602/27854 | 168/1020 | 1770/28874 |
| fixed, 31 Oct pin (allmeta 84e5c56) | 26124/27854 | 974/1020 | 27098/28874 |
| fixed, current pin (allmeta 9c76449) | 26124/27854 | 1002/1020 | 27126/28874 |

(Intermediate pin ebd8d10, superseded by 9c76449 after an off-by-one start index was found (PREREG A8):
27124/28874, archive commit 2be263b, fresh-validated there.)

Configurations 85/85 in every row. None of the three is N/N; no version passes every check.
3 ORACLE_FAILURE configurations (cont_k1_m5_s1.0, cont_k2_m5_s0.0, P5: R/Stan "There were 2 / 2 / 4 divergent
transitions after warmup"; no rerun per PREREG) account for 777 failing checks in each fixed row.
On the 82 oracle-OK configurations the current pin fails A2 quantiles (809), A2 ELIR (149), A2 Morita (4)
and B2 robust Morita ESS (9); every A1 and B1 check passes, and B2 mixture mean and sd pass on all 82.

B2 (PREREG A5, A6, A8, A9). The 31 Oct pin had 37 B2 robust-Morita failures. The page's mixture fit was not RBesT's
automixfit (AIC penalty, constrain_gt1, starting values, stopping rule, default draw count); the page now runs a
port of automixfit on stratified draws of its own predictive (allmeta ebd8d10, corrected in 9c76449), and with
identical draws the port reproduces RBesT's EM to 6 decimals (evidence/P36_port_vs_rbest_identical_draws.txt).
Classes of the 37 (evidence/P36_b2_classification.json): app defect, fixed 32; spec ambiguity 5 (RBesT's own
automixfit on the same predictive is itself 16-27 % from the R reference); app defect still open 0; R limitation 0.
Current failures (9; evidence/P36_b2_current.json): spec ambiguity 8, app defect open 1 by the A6 rule (cont_k10_m5_s0.0,
see limits and PREREG A11). RBesT's own seed-to-seed spread of the B2 quantity exceeds the 10 % tolerance in 12 of the 13
configurations replicated (evidence/P36_e3_summary.json); the page value lies inside R's replicate range widened by
the tolerance in 13/13. The tolerance is not changed.

A2 (PREREG A3, A4, A7). The 962 failing A2 checks are arithmetic on RBesT's own mixture. RBesT computes them less
precisely than the preregistered tolerances (qmix: uniroot with its default tol, about 1.2e-4; ess(): mode by
optimise with tol about 1.2e-4 and numerical integration). Two independent recomputations: mpmath (evidence/P36_arbiter.json)
and Rmpfr / GNU MPFR 128-bit (evidence/P36_third*.json; random sample n = 60 with seed 36004 declared before the draw,
every extreme case, then the census). By the A4 rule 962/962 keep "R less accurate" (sample 60/60, extremes 597/597,
remainder 341/341); max |page - MPFR| / tolerance 1.1e-6, min |R - MPFR| / tolerance 1.007. Flag: in 25 of the 149
ELIR rows R's value equals the integral restricted to |logit p| <= 745; the whole difference is integrand mass at
p or 1 - p below the smallest double, from components at RBesT's floor a or b = 1 + 1e-8 (definition question, see limits).

Planted defects (PREREG section 4 and A3 target-flip rule; evidence/P36_plant_delta.json for 84e5c56,
evidence/P36_plant_delta_20261103.json for 9c76449): preregistered PD1 and PD2 detected on both pins; preregistered
PD3 (+5 MCSE on the AS predictive mean) NOT detected on either pin (baseline AS difference -1.68 MCSE, so the plant lands at
+3.32 MCSE, inside the 4 MCSE tolerance). Without the post-hoc PD3b: 2 of 3 preregistered plants detected. With the
post-hoc PD3b (-5 MCSE, added after results, A3): PD3b detected, so 3 of 4 plants detected; PD3 is still not detected.
Because no fixed baseline passes every check, the preregistered criterion "each plant turns the gate to FAIL" cannot
be met by any plant (gate/plant_summary.json: BLOCKED_OR_FAILED).

## Running

From the archive root, after installing the pinned packages separately:

```
Rscript --no-environ validate.R
Rscript --no-environ validate.R --rerun-app
python -B analysis/verify_archive.py
python -B analysis/test_safeguards.py
```

R 4.6.0, RBesT 1.12-0, metafor 5.2-1 and jsonlite 2.0.0 are required.
R/versions.json pins rstan, StanHeaders and posterior from reference/session.json.
Python 3 and Node on PATH are required (PYTHON and NODE override executables).
No packages are installed by validate.R. A pre-existing .validate-work is refused.
Fresh MCMC uses the same seeds; all scientific fields must match the archived
reference exactly on the same platform. Runtime seconds and installation paths
are excluded explicitly as execution metadata. A mismatch reports the maximum
numeric difference and fails. Archived page outputs of all three versions are gated against the FRESH
reference and every count must equal expected/paper_values.json;
validate.R verifies that the recorded result is reproduced, not that it is all-pass.
--rerun-app additionally re-runs the current fixed page (9c76449) and requires exact scientific page outputs.
The post-hoc analyses need Python + mpmath (arbiter.py), R + Rmpfr 1.1-3 / gmp 0.7-5.1 (third.R) and
RBesT (e2.R, e3.R); they are not part of validate.R.

Layout follows the paper 17 archive: app snapshots, hash manifest and replayable
unified patch (app/fix.patch for the current pin, app/fix_20261031.patch for the 31 Oct pin); corpus and generator;
R oracle/installer/smoke/pins; harness; gate and per-check CSV; tests; expected counts; verifier and safeguards.
SOURCE_SHA256.json inventories all source/evidence files, excluding itself,
.git, __pycache__, and .validate-work. PREREG.sha256 pins the binding specification.

## Limits

- Original page is a plug-in normal approximation. Unsupported quantities
  are NOT_PRODUCED and fail; k=1 is refused. No fixed engine is injected into it.
- Engine changes after results (all disclosed: PREREG A3, A5, A8; failing tests first each time): 31 Oct robustify
  Beta(1,1), Morita (s = 100) and ELIR to RBesT 1.12-0's definitions (allmeta 48c3687..df84d18); 2 Nov the B2
  mixture fit to a port of RBesT's automixfit (aa3db97, ebd8d10); 3 Nov the port's knn start index (67f1281,
  9c76449). The harness passes the oracle's draw count (80,000) to the page's mixture fit (A5).
  implementation-notes.md describes the 25 Oct engine and is superseded on the mixture-fitting step.
- B2 compares two finite-mixture fits of the same predictive. RBesT's automixfit result, and the Morita ESS at its
  mode, depend on the MCMC draws and their order; RBesT's own value moves by more than the 10 % tolerance between
  seeds (E3) and between configurations with identical data (k = 1 rows, e.g. cont_k1_m0_s0.0 15.755 vs
  cont_k1_m0_s0.2 12.664) or location-shifted data (cont_k10_m0_s1.0 1.034 vs cont_k10_m5_s1.0 1.364). The page uses
  deterministic stratified draws in a fixed order, so it cannot reproduce a particular MCMC sample. One current B2
  failure (cont_k10_m5_s0.0, page 297.22, R 335.19) is recorded as an open app defect by the A6 rule. PREREG A11 traced it
  (post hoc): on the page's exact 80,000 draws RBesT gives 297.2230, and the gap to E2 (305.31) is the draw order, which
  selects one of two EM stopping paths (17 orders of the page's draws: 11 near 297, 6 near 305; 6 of 17 inside the
  tolerance). No computation defect was found and nothing was changed; the check stays failed and the seed stays 36.
- The robust Morita ESS of a multi-modal mixture is computed at the highest mode (RBesT warns that the ESS concept is
  ill-defined for multi-modal distributions); B2 inherits that.
- ELIR definition: RBesT's floor a = 1 + 1e-8 leaves integrand mass at p < 5e-324 that double precision cannot
  represent; the page includes it analytically, RBesT does not (25 ELIR rows). Which is intended is not settled here.
- Headless script execution does not validate browser layout or interactions; Figure 1 was re-captured in Edge 155
  (figures/) from pin 9c76449 on 2026-11-07, with the page's default 4,000-draw fit, not the gate's 80,000 (PREREG A11).
  Whether the AS trial data may be shown is unconfirmed.
- Self-test discrepancy: a 2e-9 relative perturbation of a 1e-9 value is below the binding max(1,abs(R)) tolerance and
  MUST pass; the self-test also checks a 2e-9 absolute perturbation fails.
- Predictive CDF tables for E2 (work36/tables, 82 files) are not archived; analysis/post_result/tables.js regenerates them.
