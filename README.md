# MAPriors reproducibility archive (paper 36)

RBesT is the reference implementation. This archive holds the full pinned R run of
2026-10-31 (baseimage, R 4.6.0, RBesT 1.12-0) and the gate results of three page versions against it.
The next allmeta release is pending: <ALLMETA_RELEASE>, <ALLMETA_RELEASE_DOI>.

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

(Intermediate pin ebd8d10, superseded by 9c76449 after its off-by-one start was found (PREREG A8): 27124/28874, archive 2be263b.)
The text below this table is completed in the final commit of 2026-11-03.

Configurations 85/85 in every row. None of the three is N/N; no version passes every check.
3 ORACLE_FAILURE configurations (cont_k1_m5_s1.0, cont_k2_m5_s0.0, P5: R/Stan divergent transitions
after warmup, 2, 2 and 4; no rerun per PREREG) account for 777 failing checks in each fixed row.
On the 82 oracle-OK configurations the current pin fails A2 quantiles (809), A2 ELIR (149), A2 Morita (4)
and B2 robust Morita ESS (11); every A1 and B1 check passes. The 31 Oct pin had 37 B2 failures; the change
between the two fixed pins is the B2 mixture fit only (PREREG A5: the page now runs a port of RBesT's automixfit).
Of the 37, 31 pass on the current pin and 6 still fail; 5 B2 checks that passed on the 31 Oct pin fail on the current
pin (B2 robust Morita 45/82 -> 71/82 on the oracle-OK configurations; B2 mean and sd pass on all 82 in both pins).
Per-configuration record and classes: evidence/P36_b2_classification.json (PREREG A6/A7).

The 962 failing A2 checks are arithmetic on RBesT's own mixture; RBesT computes them less precisely than the
preregistered tolerances (qmix uses uniroot with its default tol, about 1.2e-4; ess() integrates and locates the
mode with tolerances near 1e-4). Two independent recomputations test that attribution: mpmath (evidence/P36_arbiter.json,
PREREG A3) and an Rmpfr/GNU MPFR computation (PREREG A4, evidence/P36_third.json, sample design declared before the draw).

Planted defects (PREREG section 4 and A3 target-flip rule; evidence/P36_plant_delta.json for 84e5c56,
evidence/P36_plant_delta_20261102.json for ebd8d10): preregistered PD1 and PD2 detected on both pins; preregistered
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
--rerun-app additionally re-runs the current fixed page and requires exact scientific page outputs.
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
- Engine changes after results (all disclosed in PREREG A3 and A5, each with failing tests first): 31 Oct robustify
  Beta(1,1), Morita (s = 100) and ELIR to RBesT 1.12-0's definitions (allmeta 48c3687..df84d18); 2 Nov the B2
  mixture fit to a port of RBesT's automixfit (aa3db97, ebd8d10). The harness now passes the oracle's draw count
  (80,000) to the page's mixture fit (A5). implementation-notes.md describes the 25 Oct engine and is superseded on
  the mixture-fitting step by A5.
- B2 compares two finite-mixture fits of the same predictive. RBesT's automixfit result, and the Morita ESS at its
  mode, depend on the MCMC draws and their order; for configurations with identical data (k = 1 rows) RBesT's own
  B2 value differs between seeds by more than the 10 % tolerance (e.g. cont_k1_m0_s0.0 15.755 vs cont_k1_m0_s0.2
  12.664). The page uses deterministic stratified draws, so it cannot reproduce a particular MCMC sample.
- The robust Morita ESS of a multi-modal mixture is computed at the highest mode (RBesT warns that the ESS concept is
  ill-defined for multi-modal distributions); B2 inherits that.
- Headless script execution does not validate browser layout or interactions; Figure 1 was captured in Edge 155
  (figures/) from the 31 Oct pin and was not re-captured for ebd8d10.
- Self-test discrepancy: a 2e-9 relative perturbation of a 1e-9 value is below the binding max(1,abs(R)) tolerance and
  MUST pass; the self-test also checks a 2e-9 absolute perturbation fails.
