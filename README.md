# MAPriors reproducibility archive skeleton

RBesT is the reference implementation. This archive holds the full pinned R run of
2026-10-31 (baseimage, R 4.6.0, RBesT 1.12-0) and the gate results against it.
The next allmeta release is pending: <ALLMETA_RELEASE>, <ALLMETA_RELEASE_DOI>.

Scope A covers legacy REML against metafor (A1) and arithmetic on the identical
RBesT mixture (A2). Scope B covers posterior predictive, tau and beta summaries
(B1), and independently fitted mixture summaries and robust Morita ESS (B2).
The binding tolerances are in PREREG.md. B1 uses absolute difference <=
4 * reference MCSE + 1e-6 * max(1, abs(reference)); this is a Monte Carlo
comparison, not exact MCMC/quadrature equality. A2 and B2 have distinct targets.
Results (gate/*_summary.json, expected/paper_values.json): original page scope A
1602/27854, scope B 168/1020, total 1770/28874; fixed page scope A 26124/27854,
scope B 974/1020, total 27098/28874; configurations 85/85 in both; 3 ORACLE_FAILURE
configurations (cont_k1_m5_s1.0, cont_k2_m5_s0.0, P5: divergent transitions; no rerun).
The fixed page does NOT pass every check. On the 82 oracle-OK configurations its failures
are A2 quantiles (809), A2 ELIR (149), A2 Morita (4) and B2 robust Morita ESS (37); every
B1 check and every A1 check passes. evidence/P36_arbiter.json recomputes each failing A2
check independently (mpmath); see analysis/post_result/README.md. Planted defects
(evidence/P36_plant_delta.json): PD1 and PD2 detected; PD3 (+5 MCSE) NOT detected
(baseline AS difference -1.68 MCSE); disclosed post-result PD3b (-5 MCSE) detected.
Gate controls are separately named Gate.* quantities included in scope A and the total ledger.

From the archive root, after installing the pinned packages separately:

```
Rscript --no-environ validate.R
Rscript --no-environ validate.R --rerun-app
python -B analysis/verify_archive.py
python -B analysis/test_safeguards.py
```

R 4.6.0, RBesT 1.12-0, metafor 5.2-1 and jsonlite 2.0.0 are required.
R/versions.json must pin rstan, StanHeaders and posterior from reference/session.json.
Python 3 and Node on PATH are required (PYTHON and NODE override executables).
No packages are installed by validate.R. A pre-existing .validate-work is refused.
Fresh MCMC uses the same seeds; all scientific fields must match the archived
reference exactly on the same platform. Runtime seconds and installation paths
are excluded explicitly as execution metadata. A mismatch reports the maximum
numeric difference and fails. Archived page outputs are gated against the FRESH
reference and every count must equal expected/paper_values.json (original and fixed);
validate.R verifies that the recorded result is reproduced, not that it is all-pass.
Original expected failures are accepted only when counts match the reviewed
expected file. --rerun-app additionally requires exact scientific page outputs.

Completion sequence (carried out 2026-10-31 on baseimage):
1. Run the full R/reference.R after the machine/package gates, never the smoke
   reference as evidence. Review API behavior, diagnostics and every failure.
2. Run node --max-old-space-size=128 harness/run_engine.js and
   node --max-old-space-size=128 harness/run_original.js from this root.
3. Run gate/compare.js original and fixed, then gate/plant.js. Resolve fixed
   failures; do not change preregistered tolerances to obtain a pass.
4. Fill version pins from the reference session, expected counts from reviewed
   gate summaries, and every placeholder field. Replace reference/README.md with an
   accurate run record. Record release placeholders as pending until supplied.
5. Run python -B analysis/generate_inventory.py after final evidence is copied,
   then verify and safeguard tests. Manager initializes the plain folder as a
   repository and runs validate.R from an exported archive copy.

Layout follows the paper 17 archive: app snapshots, hash manifest and replayable
unified patch; corpus and generator; R oracle/installer/smoke/pins; harness;
gate and per-check CSV; tests; expected counts; verifier and safeguards.
SOURCE_SHA256.json inventories all source/evidence files, excluding itself,
.git, __pycache__, and .validate-work. PREREG.sha256 pins the binding specification.

Limits: original page is a plug-in normal approximation. Unsupported quantities
are NOT_PRODUCED and fail; k=1 is refused. No fixed engine is injected into it.
The original binary predictive integrates its logit-normal distribution only.
On 2026-10-31 the fixed engine's robustify (Beta(1,1)), Morita (s = 100) and ELIR
were changed to RBesT 1.12-0's definitions with failing tests first (allmeta commits
48c3687..df84d18; tests/engine.test.js 13/13 fixed, 0/13 original). Mixture AIC
defaults remain as in implementation-notes.md. RBesT's own qmix (uniroot, tol about
1.2e-4) and Gauss-quadrature ELIR (rel_tol 1e-4) are less precise than the A2
tolerances, so those A2 failures reflect the oracle (evidence/P36_arbiter.json).
Headless script execution does not validate browser layout or interactions; Figure 1
was captured in Edge 155 (figures/).

Self-test discrepancy: a 2e-9 relative perturbation of a 1e-9 value is below the
binding max(1,abs(R)) tolerance and MUST pass. The self-test also checks a 2e-9
absolute perturbation fails. Real plants are not certified unless their baseline
passes and the targeted check fails; unavailable AS/MCSE is explicitly blocked.
Because the fixed baseline does not pass every check, gate/plant_summary.json reports
BLOCKED_OR_FAILED for all three plants by that rule; the target-flip evaluation is in
evidence/P36_plant_delta.json (post-result, disclosed).
