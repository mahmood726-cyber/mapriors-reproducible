"""Shared fail-closed scientific equality, version and expected-count gates."""
import math
FIELDS=['passed','total','configurations','scopes','quantities','oracle_failure_count']
def require(ok,message):
    if not ok:raise ValueError(message)
def check_versions(pins,session):
    require(pins['R']==session['R']=='4.6.0','R version mismatch')
    required={'RBesT':'1.12-0','metafor':'5.2-1','jsonlite':'2.0.0'}
    require(set(pins['packages'])==set(required)|{'rstan','StanHeaders','posterior'},'Package pin set')
    actual={x['package']:x['version'] for x in session['packages']}
    for p,v in pins['packages'].items():
        require(isinstance(v,str) and v and v!='TO_FILL','Unfilled version '+p)
        require(actual.get(p)==v and (p not in required or v==required[p]),'Package version '+p)
    require(session['smoke_only'] is False,'Smoke session refused')
def scientific(x):
    # Timings, local script paths and installed-library paths are not scientific results.
    if isinstance(x,dict):
        return {k:scientific(v) for k,v in x.items() if k not in {'runtime_seconds'} and not (k=='path' and 'package' in x) and not (k=='page' and 'pageSha256' in x)}
    if isinstance(x,list):return [scientific(v) for v in x]
    return x
def deep_compare(a,b):
    differences=[];maximum=0.0
    def walk(a,b,p):
        nonlocal maximum
        if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):
            if not math.isfinite(a) or not math.isfinite(b):differences.append(p+': nonfinite');return
            d=abs(a-b);maximum=max(maximum,d)
            if d: differences.append(p)
        elif type(a)!=type(b):differences.append(p+': type')
        elif isinstance(a,dict):
            if set(a)!=set(b):differences.append(p+': keys')
            for k in a.keys()&b.keys():walk(a[k],b[k],p+'.'+k)
        elif isinstance(a,list):
            if len(a)!=len(b):differences.append(p+': length')
            for i,(x,y) in enumerate(zip(a,b)):walk(x,y,p+'['+str(i)+']')
        elif a!=b:differences.append(p)
    walk(scientific(a),scientific(b),'root')
    require(not differences,f'Exact scientific equality failed: max numeric diff={maximum:.17g}; {len(differences)} differences; '+', '.join(differences[:8]))
def check_expected(result,expected,tag):
    require(isinstance(expected,dict),'Expected counts unfilled: '+tag)
    for k in FIELDS:
        require(k in result and k in expected,'Missing expected field '+k)
        deep_compare(result[k],expected[k])
    # 2026-10-31 (disclosed, post-result): the reviewed result is NOT all-pass (3 ORACLE_FAILURE configurations;
    # A2 quantile/ELIR checks fail where RBesT's own uniroot/quadrature tolerances exceed the preregistered ones;
    # see evidence/P36_arbiter.json). validate.R therefore verifies that the archived result is REPRODUCED exactly
    # (fresh MCMC identical, every gate count identical to expected/) and prints the N/N; it never reports all-pass.
    require(result['configurations']==85,'Coverage '+tag)
    require(sum(x['passed'] for x in result['scopes'].values())==result['passed'],'Scope pass count')
    require(sum(x['total'] for x in result['scopes'].values())==result['total'],'Scope total count')
