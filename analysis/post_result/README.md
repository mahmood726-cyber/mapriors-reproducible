# Post-result analyses (2026-10-31, disclosed; not part of the preregistered gate)

- `arbiter.py`: for every failing A2 quantile / Morita / ELIR check on the 82 oracle-OK configurations, recomputes the
  quantity on the identical RBesT mixture with mpmath (30-40 digits) and records whether the app and/or R lie within
  the preregistered tolerance of that independent value. Output: `evidence/P36_arbiter.json`. Needs Python + mpmath.
  Run: `python arbiter.py <dir with reference/ and app_out/fixed/> gate/fixed_ledger.csv out.json`.
- `plant_delta.py`: the fixed baseline does not pass every check, so PREREG's "gate turns to FAIL" is vacuous; a plant
  is counted as detected when its target check passes in the baseline ledger and fails in the plant ledger with no
  other status change. Reads the ledgers written by `gate/plant.js`. Output: `evidence/P36_plant_delta.json`.
- `pd3b.js`: PD3 (+5 MCSE) was not detected because the baseline AS difference is -1.68 MCSE; PD3b applies -5 MCSE.
  Lane script (paths relative to the lane root); output `evidence/PD3b_*`.
- `elir_whole.py`, `morita.py`: the independent values used in page tests T10-T13.

## Added 2026-11-02 (PREREG A4-A7; post-result, disclosed)
- `third_sample.py`, `third.R`: A4 third computation (Rmpfr / GNU MPFR 128-bit) of the 962 failing A2 checks; random
  sample n = 60 (seed 36004, declared before the draw in archive commit 6304f4d) + every extreme case + census.
  Output: `evidence/P36_third.json` (raw rows) and `evidence/P36_third_summary.json` (`third_summary.py`).
- `tables.js` (node; exact predictive CDF tables from the page's own engine) and `e2.R` (RBesT automixfit on 80,000
  stratified draws of the page's predictive, two draw orders): E2, `evidence/P36_e2.json`.
- `e3.R`: RBesT's own seed-to-seed spread of the B2 quantity (replicate 0 = preregistered seed, 1-5 = seed + 1000 j):
  E3, `evidence/P36_e3.json`.
- `classify37.py`: classes of the 37 B2 disagreements of the 31 Oct pin (rule in A6): `evidence/P36_b2_classification.json`.
- `pd3b.js` now takes the archive root as argv[2] (default: the lane `validation` folder used on 31 Oct).
- `../build_expected.py`: copies the gate summaries of the three page versions into `expected/paper_values.json`.
- 2026-11-03 (A8/A9): `port_vs_rbest.R` + `dbg_port.js` (identical draws through RBesT and the page's port:
  `evidence/P36_port_vs_rbest_identical_draws.txt`), `classify_current.py` (every B2 failure of the current pin:
  `evidence/P36_b2_current.json`), `e3_summary.py` (`evidence/P36_e3_summary.json`), `pd3b_delta.py` (PD3b target-flip check).
  E2 and E3 raw outputs: `evidence/P36_e2.json`, `evidence/P36_e3.json`.
- 2026-11-07 (A11): `rootcause_order.js` + `rootcause_order.R` (cont_k10_m5_s0.0: RBesT and the port on identical 80,000 draws, 17 draw orders;
  `evidence/P36_k10m5_rootcause.json`), `identical_draws.js` + `identical_draws.R` (five further B2 failures;
  `evidence/P36_identical_draws_20261107.json`). The R scripts take the library from MAPRIORS_RLIB.
