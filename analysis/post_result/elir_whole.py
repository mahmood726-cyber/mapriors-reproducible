import json, sys, mpmath as mp
mp.mp.dps=30
def elir(comps):
    C=[(mp.mpf(repr(c['w'])),mp.mpf(repr(c['a'])),mp.mpf(repr(c['b']))) for c in comps]
    def F(e):
        lp = e - mp.log1p(mp.e**e) if e < 0 else -mp.log1p(mp.e**(-e)); lq = lp - e; p=mp.e**lp; q=mp.e**lq
        T=[(a,b,mp.log(w)+(a-1)*lp+(b-1)*lq-(mp.loggamma(a)+mp.loggamma(b)-mp.loggamma(a+b))) for w,a,b in C]
        M=max(t[2] for t in T); ws=[mp.e**(t[2]-M) for t in T]; Z=sum(ws); ws=[v/Z for v in ws]
        g=[(a-1)*q-(b-1)*p for a,b,_ in T]; h=[-(a-1)*q*q-(b-1)*p*p for a,b,_ in T]
        G=sum(v*y for v,y in zip(ws,g)); H=sum(v*(y+z*z) for v,y,z in zip(ws,h,g)); return mp.e**M*Z*(G*G-H)
    return mp.quad(F,[-mp.inf,-700,-400,-200,-100,-60,-40,-30,-20,-15,-10,-6,-3,0,3,6,10,15,20,30,40,60,100,200,400,700,mp.inf])
for cfg in sys.argv[1:]:
    r=json.load(open(f'vdata/reference/{cfg}.json')); print(cfg, mp.nstr(elir(r['A2']['MAP']['mixture']['components']),17), flush=True)
