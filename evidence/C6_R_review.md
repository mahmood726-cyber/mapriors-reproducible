# C6 offline adversarial R review

Reviewed 2026-10-25. No R process, installer, network request or .git operation was run. Line references below refer to the revised lane files; archive R copies have the same line numbers except the installer's evidence path. `mapriors-reproducible/validate.R` was reviewed and left unchanged.

Evidence boundary: RBesT, rstan and posterior source/help were not available in the lane or the inspected `C:/Program Files/R/R-4.6.0/library`. The latter contains neither RBesT nor rstan nor posterior. The user forbids network and R execution. API statements below are review expectations from known interfaces, not verification against installed 1.12-0 source. C1b instructions are local corroboration, not independent package documentation. Every version-specific unresolved assumption is explicitly marked VERIFY AT SMOKE RUN. This review does not authorize the expensive run or certify numerical agreement.

## Findings and dispositions

1. **FIXED: use the package's link-scale predictive draws before simulating new ones.**
   - File: `validation/R/reference.R:194` (also `mapriors-reproducible/R/reference.R:194`).
   - Problem: the original response-scale branch fell straight through to seeded `rnorm(beta,tau)` even if `theta_pred` existed. That is distributionally reasonable for this intercept model but unnecessarily changes the Monte Carlo sample relative to the fitted object's prediction used by automixfit.
   - Evidence: original lines 191-200 checked only `theta_resp_pred`; `predictive_parameters` already recognized both names. C1b item 5 identifies `theta_pred` as link scale.
   - Fix: prefer `theta_resp_pred`, else use `theta_pred` and apply plogis only for binomial; retain the documented finite-checked simulation fallback if neither is present. Record which branch supplied the draws. No warmup handling or priors changed.
   - VERIFY AT SMOKE RUN: inspect actual Stan parameter names and `predictive_source`; confirm these are the new-study predictive parameters used by automixfit, rather than a fitted-study parameter. If absent, manager must inspect the package model before accepting the fallback as equivalent.

2. **FIXED: installation success could disagree with next-session package resolution.**
   - File: `validation/R/install_lane_packages.R:19`, `:25`, `:29` (portable counterpart too).
   - Problem: the installer explicitly chose a matching site copy even with a stale local copy, then verified it with `loadNamespace(..., lib.loc=site)`. A new reference/validate process puts Rlib first and would pick the stale copy, failing before sampling. This is a preflight failure, not silent numerical corruption.
   - Evidence: reference.R:7, validate.R:4 and installer .libPaths order all put Rlib first, whereas old installer:24 selected the site library unconditionally when it matched.
   - Fix: select a matching site copy only if no local copy exists; replace stale local copies using the pinned binary. Skip reinstallation of already matching selected packages. Explicit posterior installation remains unchanged.
   - VERIFY AT SMOKE RUN: in a fresh R process compare the printed package paths/versions with Rlib_versions.txt. Dependency loading inside an already-used R process is not sufficient evidence.

3. **VERIFY AT SMOKE RUN: gMAP formals and sampling-option consumption.**
   - File: `validation/R/reference.R:28`, `:169`, `:170`.
   - Problem: recording getOption() proves the values were set, not that gMAP consumed those names. Passing an unsupported seed/cores argument could error or be ignored through `...`.
   - Evidence/assessment: `cbind(r,n-r) ~ 1 | study` for binomial and `cbind(y,se) ~ 1 | study` for gaussian match the expected RBesT interface. Family functions `binomial`/`gaussian` are the conventional accepted form. HalfNormal with two-column `(0, scale)` and beta `(mean, sd)` follow C1b items 1/4. No gMAP sigma argument is present. Expected RBesT behavior is to forward sampling controls such as seed/cores through `...`, with MC defaults coming from RBesT.MC.chains/warmup/iter/thin; seed need not be a named formal of gMAP to be valid. `set.seed(c$seed)` alone does not prove the explicit Stan seed was consumed.
   - Fix/disposition: no speculative signature rewrite. Before full run, inspect `formals(RBesT::gMAP)` and its implementation/defaults for seed, cores and all four MC options. Smoke must retain exactly 1000 iterations x 1 chain; full run exactly 20000 x 4. Those dimensions are already asserted after extraction (reference.R:182); wrong option defaults therefore fail closed rather than silently passing. Check actual Stan seed/sampling arguments and warmup/thin, not just session.json. Total iter includes warmup in rstan; 22000 minus 2000 is correct if these options are consumed as intended.

4. **VERIFY AT SMOKE RUN: Gaussian weights are especially consequential.**
   - File: `validation/R/reference.R:74`, `:175`.
   - Problem: crohn uses se=88/sqrt(n) plus weights=n. If weights exponentiate or additionally scale this already specified likelihood, the oracle would silently use different information than intended. If they describe sample sizes for unit-information scale estimation, they are appropriate and must not be removed reflexively.
   - Evidence: only crohn receives weights; all synthetic normal configurations omit them. C1b explicitly requests this distinction. The target Gaussian likelihood is y_i conditional on theta_i ~ Normal(theta_i, se_i), with tau between studies; n must not count twice.
   - Fix/disposition: retain the authorized call. Inspect gMAP's Gaussian weight processing/Stan data and establish that weights supply sample-size/reference-scale information without a second likelihood weighting. AS smoke cannot answer this. Manager needs a short Gaussian check or installed-source inspection before the expensive corpus. Verify derived se, effective likelihood SDs, inferred scale, and explicit sigma=88 on the fitted mixture. Do not infer semantics from the argument name alone.

5. **Extraction and diagnostics look structurally correct; parameter identity remains VERIFY AT SMOKE RUN.**
   - File: `validation/R/reference.R:105`, `:110`, `:181`, `:207`.
   - Problem: an incorrect object slot or parameter selection can either stop the run or summarize the wrong distribution.
   - Evidence/assessment: gMAP is expected to hold a stanfit in `$fit`; recursive discovery avoids hard-coding this and requires exactly one stanfit. rstan extract(permuted=FALSE, inc_warmup=FALSE) returns iterations x chains x parameters. `parameter()` restores a matrix for one-chain smoke and accepts scalar/[1]/[1,1] names, rejecting zero or multiple matches. get_sampler_params also explicitly excludes warmup. No warmup inclusion bug found.
   - Fix/disposition: no change to extraction. Print class(fit$fit), discovered stanfit count, dim(draws), and predictive/beta/tau dimnames in the manager's smoke inspection. Confirm scalar intercept and one tau stratum. The discovery recursion is limited to list members/depth three; an unexpected representation fails instead of silently selecting a default.

6. **VERIFY AT SMOKE RUN: automixfit/summary and normal sigma dispatch.**
   - File: `validation/R/reference.R:126`, `:133`, `:228`, `:231`.
   - Problem: wrong mixture class/summary shape or a non-exported sigma accessor would stop the run; a wrong normal reference scale would corrupt ESS/updates.
   - Evidence/assessment: expected automixfit(gMAP) output is a betaMix for binomial or normMix for gaussian, with rows (w,a,b) or (w,m,s). sigma is the normal mixture's unit-information observation SD, distinct from each component s. The code sets sigma on normal mixtures before robustification, updates and ESS. It expects summary(mix) to be a named vector containing mean and sd. These shapes and the exported `RBesT::sigma` / `sigma<-` dispatch require installed-version confirmation.
   - Fix/disposition: retain documented C1b accessor/replacement and automixfit(fit). Inspect class, rownames, str(summary(mix)), namespace exports and sigma before/after replacement on a normal mixture. Confirm replacement preserves component parameters. AS checks betaMix only; include a cheap deterministic normal-mixture API probe as part of manager smoke, without another expensive gMAP fit.

7. **VERIFY AT SMOKE RUN: conjugate mixture utility signatures/defaults.**
   - File: `validation/R/reference.R:140`, `:143`, `:147`, `:237`.
   - Problem: S3 generic formals alone can hide required method arguments; a silently ignored sigma/n argument could yield wrong normal results.
   - Evidence/assessment: expected interfaces are robustify(prior, weight, mean, ...) with method-specific n (default one information unit) and normal sigma; ess(prior, method=...) with method names "elir", "moment", "morita" and normal sigma; postmix(prior, r, n) for beta and postmix(prior, m, n, sigma) or the supported direct-se alternative for normal. Current code supplies r and n, or m/n/sigma; it does not rely on a missing n. `dmix(mix,x)`, `pmix(mix,q)`, `qmix(mix,p)` correctly put the mixture first. No evidence supports reversing these arguments or replacing normal m by mean. The implicit robust n=1 is a version-specific default worth checking explicitly.
   - Fix/disposition: leave calls unchanged. Inspect the betaMix/normMix S3 methods (including sigma and summary), not just generics; verify n=1 for robustify, weight as the added robust fraction, and sigma as observation SD. For an independent deterministic check use a single Beta(2,3): postmix(r=12,n=40) must yield Beta(14,31). With a single Normal(0,1) and observation sigma=2, m=1,n=4, updated mean must be 0.5 and SD sqrt(0.5); moment ESS must be 4. At robust weight 0.2, check original weight 0.8 and robust component's specified mean/scale. Check pmix(qmix(...)) at interior probabilities. This is a smoke checklist, not an executed test or a Morita equivalence claim.

8. **posterior matrix calls appear correct; VERIFY AT SMOKE RUN installed version/finite output.**
   - File: `validation/R/reference.R:117`, `:209`.
   - Problem: flattening chains before MCSE/Rhat would discard serial/chain structure; one-chain smoke is not proof of four-chain convergence.
   - Evidence/assessment: posterior 1.x mcse_mean, mcse_sd, mcse_quantile(probs=...) and rhat accept an iterations x chains matrix for one variable. Code uses matrices for diagnostics and only pools for point estimates. rhat uses splitting and can be computed from one sufficiently long chain; its smoke value is not validation. Full runs require finite Rhat <=1.01 and zero divergences. Final finite checking also rejects non-finite MCSE on otherwise successful records.
   - Fix/disposition: no API change. Check scalar finite outputs for each statistic on AS. Degenerate/extreme cases can still yield NA diagnostics and appropriately become ORACLE_FAILURE. Smoke bypasses the convergence gate only, not the final finite check. Do not interpret a smoke OK as scientific acceptance.

9. **VERIFY AT SMOKE RUN: smoke coverage is intentionally incomplete.**
   - File: `validation/R/oracle_smoke.R:7`; reference.R:40.
   - Problem: AS-only smoke cannot establish Gaussian formula/weight behavior, normMix dispatch, or all package-data schemas; failures could otherwise first occur during the 85-case run.
   - Evidence: wrapper sources the implementation into an environment with oracle_smoke_mode=TRUE; selection is exactly AS. Current manifest places AS at index 1, so the retained index/seed assertion is consistent. Archive path rewrites correctly point to archive corpus/Rlib/reference; lane paths point two levels up. Smoke output goes to a temporary directory and is labelled smoke_only.
   - Fix/disposition: leave the explicitly requested AS-only wrapper intact. Manager should inspect normal methods and run the deterministic normal checks in finding 7, plus inspect crohn/colitis/transplant data schemas without fitting, before approving the expensive run. Preserve their output with the AS smoke output.

10. **VERIFY AT SMOKE RUN: exact dependency/RNG provenance is not yet closed.**
   - File: `validation/R/reference.R:12`, `validation/R/install_lane_packages.R:31`, `mapriors-reproducible/validate.R:8`, `:35`.
   - Problem: lane reference pins only RBesT/metafor/jsonlite; rstan/StanHeaders/posterior are inventoried but not version constrained. The installer uses current binaries for dependencies. `--no-environ` still permits startup profiles, so RNGkind/options can differ between machines; per-configuration set.seed does not reset RNGkind. Exact scientific replay is stricter than an MCMC-tolerance comparison.
   - Evidence: R/versions.json still has TO_FILL for the three dependencies. validate.R correctly refuses those placeholders and enforces exact versions after manager pinning, then runs a fresh child R process. It quotes subprocess args, checks nonzero status, refuses a reused work directory and invokes archive verification before sampling. No obvious subprocess/path bug found when invoked as documented from the archive root. Different numerical builds can still break exact replay even with equal package version strings.
   - Fix/disposition: no invented version pins or RNG changes. Confirm rstan is in the reviewed 2.32 line and posterior in 1.x, record exact dependency versions/build context and RNGkind, inspect startup settings, fill archive pins only from actual installed evidence. Verify fresh child sessions resolve the same libraries. The installer deliberately stops if pinned Windows binaries are unavailable; do not substitute versions. Full validate.R replay remains manager work; no success claim is made here.

## Offline verification

See `validation/evidence/C6_verification.json` for exact command arrays, working directories, exit codes and stdout. Verification checks corpus preparation, archive inventory/patch replay, lane-to-archive path normalization, both focused source fixes and append-only log prefixes. These are static/tooling checks, not R syntax parsing, API execution or numerical validation. Archive report copy: `mapriors-reproducible/evidence/C6_R_review.md`.
