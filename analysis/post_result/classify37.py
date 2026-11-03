"""Classify the 37 B2 robust-Morita disagreements of the 31 Oct pin (post-hoc, PREREG A5/A6). Reads only archived
results; computes nothing new except ratios.
python classify37.py <archive_root> <e2_dir> <out.json> [ledger of the intermediate pin ebd8d10]
Inputs: gate/fixed_20261031_ledger.csv (31 Oct pin, 84e5c56), gate/fixed_ledger.csv (current pin 9c76449), reference/*.json,
e2_dir/<id>.json (RBesT automixfit on 80,000 stratified draws of the page's predictive, 2 draw orders; the tight and unconstrained variants were dropped for run time, fields null).
Classes (fixed before the new-pin gate result was read):
  APP_DEFECT_FIXED     31 Oct pin fails, new pin passes, and RBesT automixfit on the page's predictive (E2, first order)
                       is within the B2 tolerance of R -> the page's fitting step deviated from automixfit.
  APP_DEFECT_OPEN      E2 within tolerance of R but the new pin still fails -> the port is not yet faithful.
  SPEC_AMBIGUITY       E2 (RBesT's own algorithm on the same predictive) is itself outside the tolerance of R, or the
                       two E2 orders differ from each other by more than the tolerance -> the B2 quantity is not
                       determined to 10 % by the predictive (automixfit local optimum / draw-order dependence).
  R_LIMITATION         reserved: R's value is shown wrong by an independent computation of the same quantity.
"""
import csv, json, sys, os
def ledger(p):
    return {(r['config'], r['quantity']): r for r in csv.DictReader(open(p, encoding='utf-8'))}
root, e2dir, out = sys.argv[1:4]
mid = ledger(sys.argv[4]) if len(sys.argv) > 4 else None
old = ledger(os.path.join(root, 'gate', 'fixed_20261031_ledger.csv'))
new = ledger(os.path.join(root, 'gate', 'fixed_ledger.csv'))
bad = {'cont_k1_m5_s1.0', 'cont_k2_m5_s0.0', 'P5'}
rows = [k for k, r in old.items() if k[1] == 'B2.ess_robust_0_2' and r['pass'] != 'true' and k[0] not in bad]
assert len(rows) == 37, len(rows)
res = []
for cfg, q in sorted(rows):
    o, n = old[(cfg, q)], new[(cfg, q)]
    R = float(o['R']); tol = float(o['tolerance'])
    e2 = json.load(open(os.path.join(e2dir, cfg + '.json')))
    e_first = e2['fits'][0]['ess']; e_all = [f['ess'] for f in e2['fits']]
    e_in = abs(e_first - R) <= tol; e_spread = max(e_all) - min(e_all)
    new_pass = n['pass'] == 'true'
    if not e_in or e_spread > tol:
        cls = 'SPEC_AMBIGUITY'
    elif new_pass:
        cls = 'APP_DEFECT_FIXED'
    else:
        cls = 'APP_DEFECT_OPEN'
    res.append({'config': cfg, 'R': R, 'tolerance': tol, 'page_20261031': float(o['app']), 'page_new': float(n['app']),
                'new_pass': new_pass, 'page_ebd8d10': float(mid[(cfg, q)]['app']) if mid else None, 'pass_ebd8d10': (mid[(cfg, q)]['pass'] == 'true') if mid else None, 'ratio_old': float(o['app']) / R - 1, 'ratio_new': float(n['app']) / R - 1,
                'E2_orders': e_all, 'E2_ratio_first': e_first / R - 1, 'E2_tight': e2.get('tight', {}).get('ess'),
                'E2_unconstrained': e2.get('unconstrained', {}).get('ess'), 'R_ess_on_old_page_mixture': e2['R_ess_on_app_mixture'],
                'K_old_page': e2['app_K'], 'K_R': e2['R_ref_K'], 'K_E2': [f['K'] for f in e2['fits']], 'class': cls})
summary = {}
for r in res: summary[r['class']] = summary.get(r['class'], 0) + 1
json.dump({'summary': summary, 'rows': res}, open(out, 'w'), indent=1)
print(summary)
for r in res:
    print(f"{r['config']:22s} R={r['R']:9.3f} old={r['page_20261031']:9.3f} ({r['ratio_old']:+.3f}) new={r['page_new']:9.3f} ({r['ratio_new']:+.3f}) E2={','.join('%.3f' % v for v in r['E2_orders'])} ({r['E2_ratio_first']:+.3f}) {r['class']}")
