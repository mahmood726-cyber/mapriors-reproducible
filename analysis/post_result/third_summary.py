"""Summarise the A4 third computation. python third_summary.py third_S_X.json third_C.json out.json"""
import json, sys, re, collections
sx = json.load(open(sys.argv[1]))['results']; c = json.load(open(sys.argv[2]))['results']
rows = sx + c
assert len(rows) == 962 and len({(r['config'], r['quantity']) for r in rows}) == 962, len(rows)
def qc(q):
    m = re.search(r'quantiles\.(q2\.5|q50|q97\.5)$|ess\.(elir|morita)$', q); return m.group(1) or m.group(2)
def count(rs):
    k = collections.Counter(r['class'] for r in rs); return dict(sorted(k.items()))
out = {'n_total': len(rows), 'all': count(rows),
       'S_random_60': count([r for r in sx if 'S' in r['stratum'].split('+')]),
       'X_extremes': count([r for r in sx if any(t.startswith('X') for t in r['stratum'].split('+'))]),
       'X_by_stratum': {t: count([r for r in sx if t in r['stratum'].split('+')]) for t in ['X_ratio', 'X_abs', 'X_probe', 'X_boundary']},
       'C_census_rest': count(c),
       'by_quantity_class': {k: count([r for r in rows if qc(r['quantity']) == k]) for k in ['q2.5', 'q50', 'q97.5', 'elir', 'morita']},
       'max_abs_app_minus_third_over_tol': max(abs(r['app_minus_third']) / r['tolerance'] for r in rows if r['third'] is not None),
       'min_abs_R_minus_third_over_tol': min(abs(r['R_minus_third']) / r['tolerance'] for r in rows if r['third'] is not None),
       'max_abs_mpmath_minus_third': max(abs(r['mpmath_minus_third']) for r in rows if isinstance(r.get('mpmath_minus_third'), (int, float))),
       'not_R_less_accurate_rows': [r for r in rows if r['class'] != 'R_LESS_ACCURATE'],
       'elir_beyond_double': sorted([{'config': r['config'], 'quantity': r['quantity'], 'app': r['app'], 'R': r['R'], 'third': r['third'],
            'part_beyond_double_range': r.get('elir_part_beyond_double_range'), 'third_minus_beyond': r['third'] - (r.get('elir_part_beyond_double_range') or 0)}
            for r in rows if (r.get('elir_part_beyond_double_range') or 0) > 1e-6], key=lambda x: -x['part_beyond_double_range'])}
json.dump(out, open(sys.argv[3], 'w'), indent=1)
for k, v in out.items():
    if k not in ('not_R_less_accurate_rows', 'elir_beyond_double'): print(k, v)
print('non-R_LESS rows:', len(out['not_R_less_accurate_rows']))
for r in out['not_R_less_accurate_rows'][:20]: print(' ', r['config'], r['quantity'], r['app'], r['R'], r['third'], r['class'])
print('ELIR rows with a part beyond the double range:', len(out['elir_beyond_double']))
for r in out['elir_beyond_double'][:12]: print(' ', r)
