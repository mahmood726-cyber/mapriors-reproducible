"""Classify every B2 robust-Morita failure of the CURRENT pin (9c76449) with the A6 rule (PREREG A8). Reads archived
results only. python classify_current.py <archive_root> <e2_dir> <e3_dir> <out.json>"""
import csv, json, sys, os
root, e2dir, e3dir, out = sys.argv[1:5]
L = {(r['config'], r['quantity']): r for r in csv.DictReader(open(os.path.join(root, 'gate', 'fixed_ledger.csv'), encoding='utf-8'))}
O = {(r['config'], r['quantity']): r for r in csv.DictReader(open(os.path.join(root, 'gate', 'fixed_20261031_ledger.csv'), encoding='utf-8'))}
bad = {'cont_k1_m5_s1.0', 'cont_k2_m5_s0.0', 'P5'}
rows = []
for (cfg, q), r in sorted(L.items()):
    if q != 'B2.ess_robust_0_2' or r['pass'] == 'true' or cfg in bad: continue
    R, tol, page = float(r['R']), float(r['tolerance']), float(r['app'])
    e2 = json.load(open(os.path.join(e2dir, cfg + '.json'))); e = [f['ess'] for f in e2['fits']]
    cls = 'SPEC_AMBIGUITY' if (abs(e[0] - R) > tol or max(e) - min(e) > tol) else 'APP_DEFECT_OPEN'
    e3p = os.path.join(e3dir, cfg + '.json'); e3 = json.load(open(e3p)) if os.path.exists(e3p) else None
    reps = [x['ess'] for x in e3['replicates']] if e3 else None
    rows.append({'config': cfg, 'R': R, 'tolerance': tol, 'page_9c76449': page, 'ratio': page / R - 1,
                 'in_37_of_31Oct': O[(cfg, q)]['pass'] != 'true', 'E2_orders': e, 'E2_ratio_first': e[0] / R - 1,
                 'page_minus_E2_first_over_tol': (page - e[0]) / tol, 'E3_R_replicates': reps,
                 'E3_page_inside_R_range_widened': (min(reps) - tol <= page <= max(reps) + tol) if reps else None,
                 'E3_R_spread_over_tol': ((max(reps) - min(reps)) / tol) if reps else None, 'class': cls})
s = {}
for r in rows: s[r['class']] = s.get(r['class'], 0) + 1
json.dump({'pin': '9c76449', 'n_failing_B2_morita_oracle_ok': len(rows), 'summary': s, 'rows': rows}, open(out, 'w'), indent=1)
print(len(rows), s)
for r in rows:
    print(f"{r['config']:20s} R={r['R']:9.3f} page={r['page_9c76449']:9.3f} ({r['ratio']:+.3f}) E2={','.join('%.3f' % v for v in r['E2_orders'])} ({r['E2_ratio_first']:+.3f}) E3={'' if not r['E3_R_replicates'] else ','.join('%.2f' % v for v in r['E3_R_replicates'])} {r['class']}")
