"""Independent arbiter (mpmath, 40 digits) for failing A2 quantile / ESS checks. Post-result, disclosed.
python arbiter.py VDATA_DIR LEDGER_CSV OUT_JSON"""
import json, csv, re, sys, mpmath as mp
mp.mp.dps = 40
vd, ledger, out = sys.argv[1:4]
bad = {'cont_k1_m5_s1.0', 'cont_k2_m5_s0.0', 'P5'}
def mix_of(ref, label):
    if label == 'MAP': return ref['A2']['MAP']
    w = float(label.split('robust.')[1]); return [x for x in ref['A2']['robust'] if abs(x['weight'] - w) < 1e-12][0]['result']
def comps(m): return m['family'], [(mp.mpf(repr(c['w'])), mp.mpf(repr(c.get('a', c.get('m')))), mp.mpf(repr(c.get('b', c.get('s'))))) for c in m['components']]
def cdf(fam, C, x):
    x = mp.mpf(x)
    if fam == 'beta': return sum(w * mp.betainc(a, b, 0, x, regularized=True) for w, a, b in C)
    return sum(w * mp.ncdf((x - m) / s) for w, m, s in C)
def quant(fam, C, p, guess, other):
    p = mp.mpf(p); a = mp.mpf(guess); b = mp.mpf(other); d = abs(a-b) + mp.mpf(10)**-12
    lo, hi = min(a, b) - d, max(a, b) + d
    if fam == 'beta': lo, hi = max(lo, mp.mpf(10)**-300), min(hi, 1 - mp.mpf(10)**-30)
    f = lambda x: cdf(fam, C, x) - p
    for _ in range(400):  # plain bisection on the bracket (monotone CDF)
        mid = (lo + hi) / 2
        if f(mid) > 0: hi = mid
        else: lo = mid
        if hi - lo < mp.mpf(10)**-25 * max(1, abs(mid)): break
    if not (f(lo) <= 0 <= f(hi)): raise ValueError('bracket')
    return (lo + hi) / 2
def logpdf_terms(fam, C, x):
    out = []
    for w, a, b in C:
        if fam == 'beta': out.append((w, a, b, mp.log(w) + (a-1)*mp.log(x) + (b-1)*mp.log(1-x) - (mp.loggamma(a)+mp.loggamma(b)-mp.loggamma(a+b))))
        else: out.append((w, a, b, mp.log(w) - ((x-a)/b)**2/2 - mp.log(b*mp.sqrt(2*mp.pi))))
    return out
def info_at(fam, C, x):
    T = logpdf_terms(fam, C, x); M = max(t[3] for t in T); ws = [mp.e**(t[3]-M) for t in T]; Z = sum(ws); ws = [v/Z for v in ws]
    if fam == 'beta': g = [(a-1)/x-(b-1)/(1-x) for w,a,b,_ in T]; h = [-(a-1)/x**2-(b-1)/(1-x)**2 for w,a,b,_ in T]
    else: g = [-(x-a)/b**2 for w,a,b,_ in T]; h = [-1/b**2 for w,a,b,_ in T]
    G = sum(v*y for v,y in zip(ws,g)); H = sum(v*(y+z*z) for v,y,z in zip(ws,h,g)); return G*G-H, G, mp.e**M*Z
def mode(fam, C, guess):
    x = mp.mpf(guess)
    for _ in range(200):
        I, G, f = info_at(fam, C, x); step = G/I; x = x + step
        if abs(step) < mp.mpf(10)**-30: break
    return x
def morita(fam, C, sigma, app_mode_guess):
    x = mode(fam, C, app_mode_guess); I, G, f = info_at(fam, C, x); s = 100
    if fam == 'beta':
        a0, b0 = x/s, (1-x)/s; i0 = (a0-1)/x**2 + (b0-1)/(1-x)**2
        pd0 = sum(w*b/(a+b) for w,a,b in C); E = pd0/(1-x)**2 + (1-pd0)/x**2; return (I-i0)/E
    return (I - 1/(s*max(b**2 for w,a,b in C))) * mp.mpf(repr(sigma))**2
def elir(fam, C, sigma):
    if fam == 'beta':
        def F(e):
            lp = e - mp.log1p(mp.e**e) if e < 0 else -mp.log1p(mp.e**(-e)); lq = lp - e; p = mp.e**lp; q = mp.e**lq
            T = []
            for w,a,b in C: T.append((a,b,mp.log(w)+(a-1)*lp+(b-1)*lq-(mp.loggamma(a)+mp.loggamma(b)-mp.loggamma(a+b))))
            M = max(t[2] for t in T); ws = [mp.e**(t[2]-M) for t in T]; Z = sum(ws); ws = [v/Z for v in ws]
            g = [(a-1)*q-(b-1)*p for a,b,_ in T]; h = [-(a-1)*q*q-(b-1)*p*p for a,b,_ in T]
            G = sum(v*y for v,y in zip(ws,g)); H = sum(v*(y+z*z) for v,y,z in zip(ws,h,g)); return mp.e**M*Z*(G*G-H)
        # whole real line: components at RBesT's constrain_gt1 floor (a = 1 + eps) decay like exp(eps * logit) and
        # carry mass beyond any finite cut (P1: 0.0199 below logit -700)
        return mp.quad(F, [-mp.inf,-700,-400,-200,-100,-60,-40,-30,-20,-15,-10,-6,-3,0,3,6,10,15,20,30,40,60,100,200,400,700,mp.inf])
    def F(x):
        I, G, f = info_at(fam, C, x); return f*I
    lo = min(m-40*s for w,m,s in C); hi = max(m+40*s for w,m,s in C)
    pts = sorted(set([lo, hi] + [m+k*s for w,m,s in C for k in (-8,-4,-2,-1,0,1,2,4,8)]))
    return mp.quad(F, pts) * mp.mpf(repr(sigma))**2
rows = [r for r in csv.DictReader(open(ledger, encoding='utf-8')) if r['pass'] != 'true' and r['config'] not in bad]
res = []; cache = {}
for r in rows:
    m = re.match(r'A2\.(MAP|robust\.0\.\d)\.(quantiles\.(q2\.5|q50|q97\.5)|ess\.(morita|elir))$', r['quantity'])
    if not m: continue
    ref = json.load(open(f"{vd}/reference/{r['config']}.json")); app = json.load(open(f"{vd}/app_out/fixed/{r['config']}.json"))
    M = mix_of(ref, m.group(1)); fam, C = comps(M['mixture']); sigma = M['mixture'].get('sigma') or 1
    a, R = float(r['app']), float(r['R'])
    try:
        if m.group(3): ind = quant(fam, C, {'q2.5': '0.025', 'q50': '0.5', 'q97.5': '0.975'}[m.group(3)], a, R)
        elif m.group(4) == 'morita':
            # mode starting point: largest-density point among a coarse grid
            lo, hi = (mp.mpf('1e-6'), 1-mp.mpf('1e-6')) if fam == 'beta' else (min(c[1]-4*c[2] for c in C), max(c[1]+4*c[2] for c in C))
            grid = [lo + (hi-lo)*i/2000 for i in range(2001)]; g0 = max(grid, key=lambda x: info_at(fam, C, x)[2])
            ind = morita(fam, C, sigma, g0)
        else: ind = elir(fam, C, sigma)
        ind = float(ind)
    except Exception as e:
        ind = None
    tol = float(r['tolerance'])
    res.append({'config': r['config'], 'quantity': r['quantity'], 'app': a, 'R': R, 'independent': ind, 'tolerance': tol,
                'app_minus_ind': None if ind is None else a-ind, 'R_minus_ind': None if ind is None else R-ind,
                'app_within_tol_of_ind': None if ind is None else abs(a-ind) <= tol, 'R_within_tol_of_ind': None if ind is None else abs(R-ind) <= tol})
json.dump(res, open(out, 'w'), indent=1)
import collections
c = collections.Counter((re.sub(r'robust\.0\.\d', 'robust', x['quantity']), x['app_within_tol_of_ind'], x['R_within_tol_of_ind']) for x in res)
for k, v in sorted(c.items(), key=str): print(k, v)
print('rows', len(res), 'no-independent', sum(x['independent'] is None for x in res))
