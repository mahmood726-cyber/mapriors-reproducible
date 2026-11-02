"""Draw the A4 third-computation sample (declared in PREREG A4 before this script was run).
python third_sample.py <archive_root> <out_dir>
Writes: cases_S_X.json (random sample S + extreme set X, each row tagged with its strata) and cases_C.json (census remainder).
"""
import json, random, sys, os, re, hashlib
root, out = sys.argv[1], sys.argv[2]
path = os.path.join(root, 'evidence', 'P36_arbiter.json')
digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
assert digest == 'd428922e0cfcc76db7a0005c7a2480b53cbde8edaf4daf2c58c0bb1c2db3e019', digest
rows = json.load(open(path))
assert len(rows) == 962
rows.sort(key=lambda r: (r['config'], r['quantity']))
key = lambda r: (r['config'], r['quantity'])
SEED, N = 36004, 60
S = random.Random(SEED).sample(rows, N)
strata = {key(r): set(['S']) for r in S}
def cls(q):
    m = re.search(r'quantiles\.(q2\.5|q50|q97\.5)$|ess\.(elir|morita)$', q)
    return m.group(1) or m.group(2)
def mixture(config, quantity):
    ref = json.load(open(os.path.join(root, 'reference', config + '.json')))
    lab = re.match(r'A2\.(MAP|robust\.0\.\d)\.', quantity).group(1)
    if lab == 'MAP':
        return ref['A2']['MAP']['mixture']
    w = float(lab.split('robust.')[1])
    return [x for x in ref['A2']['robust'] if abs(x['weight'] - w) < 1e-12][0]['result']['mixture']
def add(r, tag):
    strata.setdefault(key(r), set()).add(tag)
for c in ['q2.5', 'q50', 'q97.5', 'elir', 'morita']:
    sub = [r for r in rows if cls(r['quantity']) == c]
    for r in sorted(sub, key=lambda r: -abs(r['app'] - r['R']) / r['tolerance'])[:5]:
        add(r, 'X_ratio')
    for r in sorted(sub, key=lambda r: -abs(r['app'] - r['R']))[:5]:
        add(r, 'X_abs')
for r in rows:
    if r['config'] in ('P1', 'P2'):
        add(r, 'X_probe')
    m = mixture(r['config'], r['quantity'])
    if m['family'] == 'beta' and min(min(c['a'], c['b']) for c in m['components']) < 1.001:
        add(r, 'X_boundary')
sx, rest = [], []
for r in rows:
    t = strata.get(key(r))
    rr = dict(r)
    if t:
        rr['stratum'] = '+'.join(sorted(t)); sx.append(rr)
    else:
        rr['stratum'] = 'C'; rest.append(rr)
# ELIR rows last within each file so the cheap rows finish first
order = lambda r: (cls(r['quantity']) == 'elir', r['config'], r['quantity'])
sx.sort(key=order); rest.sort(key=order)
os.makedirs(out, exist_ok=True)
json.dump(sx, open(os.path.join(out, 'cases_S_X.json'), 'w'), indent=0)
json.dump(rest, open(os.path.join(out, 'cases_C.json'), 'w'), indent=0)
print('seed', SEED, 'S', len(S), 'S+X', len(sx), 'C', len(rest), 'total', len(sx) + len(rest))
print('S keys', sorted(key(r) for r in S)[:5], '...')
