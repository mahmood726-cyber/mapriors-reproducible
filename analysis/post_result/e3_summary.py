"""Summarise E3 (RBesT seed-to-seed spread of the B2 quantity). python e3_summary.py <archive_root> <e3_dir> <out.json>
Page values are read from the CURRENT archive app_out/fixed (pin 9c76449) and, for reference, from the
ebd8d10 ledger the E3 configurations were chosen on (page_ebd8d10 field recorded by e3.R)."""
import json, glob, os, sys
root, d, out = sys.argv[1:4]
rows = []
for f in sorted(glob.glob(os.path.join(d, '*.json'))):
    e = json.load(open(f))
    reps = [r['ess'] for r in e['replicates']]
    R = e['R_reference']; tol = 0.10 * abs(R)
    page = json.load(open(os.path.join(root, 'app_out', 'fixed', e['id'] + '.json')))['B2']['ess_robust_0_2']
    lo, hi = min(reps), max(reps)
    rows.append({'config': e['id'], 'R_reference': R, 'replicate0_exact_double': e['replicate0_reproduces_reference'], 'replicate0_reproduces_reference': abs(reps[0] - R) <= 1e-12 * max(1, abs(R)),
                 'R_replicates': reps, 'R_K': [r['K'] for r in e['replicates']], 'R_divergences': [r['divergences'] for r in e['replicates']],
                 'R_min': lo, 'R_max': hi, 'R_spread_over_tol': (hi - lo) / tol, 'R_replicates_outside_tol_of_reference': sum(abs(v - R) > tol for v in reps),
                 'page_ebd8d10': e['page_new'], 'page_current': page, 'page_within_R_range_widened_by_tol': lo - tol <= page <= hi + tol})
s = {'n': len(rows), 'note': 'replicate 0 is compared with reference/<id>.json, which stores 15 significant digits, at 1e-12 relative; e3.R exact-double flag kept as replicate0_exact_double', 'all_replicate0_reproduce': all(r['replicate0_reproduces_reference'] for r in rows),
     'configs_where_R_spread_exceeds_tol': sum(r['R_spread_over_tol'] > 1 for r in rows),
     'configs_with_a_R_replicate_outside_tol_of_R_reference': sum(r['R_replicates_outside_tol_of_reference'] > 0 for r in rows),
     'page_current_within_R_range_widened': sum(r['page_within_R_range_widened_by_tol'] for r in rows), 'rows': rows}
json.dump(s, open(out, 'w'), indent=1)
print({k: v for k, v in s.items() if k != 'rows'})
for r in rows:
    print(f"{r['config']:20s} R={r['R_reference']:9.3f} reps=[{', '.join('%.2f' % v for v in r['R_replicates'])}] spread/tol={r['R_spread_over_tol']:.2f} page={r['page_current']:.3f} inside={r['page_within_R_range_widened_by_tol']}")
