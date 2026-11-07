# C2 implementation / review notes

> Superseded in part (note added 2026-11-07). These notes describe the engine of 25 Oct 2026. The mixture-fitting step
> was replaced by a port of RBesT automixfit (PREREG A5, A8), and robustify, Morita and ELIR changed to RBesT 1.12-0's
> definitions (PREREG A3(iv)). PREREG.md and the README Limits section are the current record. The rest of this text
> is unchanged.

The shipped implementation is the inline MAPEngine section in
`allmeta/mapriors/index.html`. Tests and the runner load that actual page with
exactly the C1 script-loader behavior. `validation/C2_engine.js` and
`validation/C2_ui.js` are implementation source fragments used to assemble the
inline sections, not runtime dependencies. No R or network was used.

## Numerical model

`MAPEngine.gMAP({family, data, tauScale, betaMean, betaSD, sigma})` accepts
`normal` with `{y,se}` rows or `binomial` with `{r,n}` rows. It also accepts
manifest-style `priors`. It returns `predictive` (mean, sd, q2_5, q50, q97_5),
`beta` (mean, sd), `tau` (mean, median), a response-scale density grid,
settings and convergence metadata. `_nodes` is internal quadrature data used
by `fitMixture`; the corpus runner and UI worker discard it after fitting.

Normal beta is integrated analytically; tau uses Gauss-Legendre quadrature.
Binomial study likelihoods use conditional-mode adaptive Gauss-Hermite
quadrature, 16 through 512 nodes. Hermite nodes use the Golub-Welsch
tridiagonal eigenvalue construction. The outer beta/tau rule doubles from
32 through 512 nodes. Conditional beta bounds are located at 42 log-density
units below the mode, within 12 prior SDs; tau is truncated at 12 prior scales.
The conditional density is log-concave. Near tau=0, predictive CDF calculation
uses the integrated Legendre representation of the conditional beta density
before Gaussian convolution; this avoids unresolved steps between beta nodes.
Tau medians likewise invert the integrated marginal Legendre representation.

Successive-order changes in all reported posterior summary quantities must be
below 1e-10 (normal) / 1e-8 (binomial), scaled by max(1,abs(value)). Failure is
explicit in `convergence`; the corpus runner returns a nonzero exit when a
configuration does not converge. This refinement criterion is a numerical
check, not a rigorous bound on total quadrature error. Independent test grids
check the normal predictive variance and AS predictive mean.

The old normal CDF was a roughly seven-digit polynomial; its quantile was
an unrefined Acklam approximation. They are replaced with tail-preserving
Cephes/Cody-style rational erfc and AS241 respectively. The legacy REML
location and heterogeneity calculations do not use these functions and are
unchanged in the smoke check.

## Mixtures and review points

Mixtures use `{family:"beta", comps:[{w,a,b}]}` or
`{family:"normal", comps:[{w,m,s}], sigma}`. Density, CDF, quantiles,
analytic moments, robustification and conjugate updates are exported.
The robust weight is the vague component weight; binary vague parameters
are mean*n and (1-mean)*n. Normal vague SD is sigma/sqrt(n).

EM fits K=1..4 candidates to a weighted predictive density grid. Beta M-steps
solve the digamma likelihood equations; normal M-steps use weighted moments.
AIC uses 16000 effective draws, based on the assumed default 4 chains and
6000 iterations minus 2000 warmup. **Manager must verify those defaults
against RBesT 1.12-0.** They differ intentionally from the preregistered
reference run's 80000 retained draws. The selected K and all AIC values are
recorded. B2 remains an approximation comparison, not component matching.

Moment ESS is exact moment matching. For ELIR, beta density is transformed
to logit coordinates INCLUDING its Jacobian; the expected prior-information
to single-observation-information ratio is integrated. Normal uses the
identity coordinate and information 1/sigma^2. The implemented Morita value
is the same local information ratio evaluated at the global transformed
prior mode. **It is explicitly a curvature analogue: RBesT's finite-sample
Morita epsilon/inflated-prior correction and its beta ESS parameterization
need oracle review.** Formula comments and UI labels disclose this limitation.
No claim of an A2 pass for those methods is made without the R reference.

## UI scope

Main Derive MAP, density, forest predictive bands, summaries, mixture ESS,
robustification, CSV, R export and the report appendix use MAPEngine.
The original REML path is selectable as "Quick normal approximation
(not RBesT model)". Supplementary design, animation, conflict and simulation
features are retained with their normal approximations, explicitly described
as such in the model result. They are not claimed to implement exact
RBesT mixture posterior operating characteristics. Quadrature runs in an
inline Blob worker; the page remains one offline file.

Headless tests verify the actual IDs used by the primary UI path, settings,
mixtures and numerical summaries. They do not substitute for browser visual
QA. The machine resource gate prevented starting a browser during this task.

## Commands

- `node allmeta/mapriors/tests/engine.test.js [page]`
- `node validation/harness/smoke.js`
- `node validation/harness/run_engine.js [page] [page-tag] [--resume]`

The runner automatically relaunches Node with a 128 MB old-space heap cap.
`--resume` reuses successful output only when page/configuration hashes match
and no reference file is present; reference-backed results are recomputed.
Missing-reference records are reused only while the reference remains absent.

The runner writes every manifest ID under `validation/app_out/<page-tag>/`.
Missing package-example data yields an explicit `NO_REFERENCE_DATA` record
and a nonzero overall exit. A2 is evaluated on the identical R mixture only
when reference JSON is present; absent mixtures are explicitly marked.
