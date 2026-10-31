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
