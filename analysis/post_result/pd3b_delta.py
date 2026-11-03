import csv,json,sys
def L(p): return {(r['config'],r['quantity']):r for r in csv.DictReader(open(p,encoding='utf-8'))}
b=L(sys.argv[1]); p=L(sys.argv[2]); t=('AS','B1.predictive.mean')
f2f=[k for k in b if b[k]['pass']=='true' and p[k]['pass']!='true']; f2p=[k for k in b if b[k]['pass']!='true' and p[k]['pass']=='true']
out={'target_check':'B1.predictive.mean','baseline_passed':sum(r['pass']=='true' for r in b.values()),'plant_passed':sum(r['pass']=='true' for r in p.values()),'total':len(b),
 'target_flipped':t in f2f,'other_flips':[k for k in f2f if k!=t]+f2p,'target_row':dict(p[t],baseline_pass=b[t]['pass']),'detected':(t in f2f) and len(f2f)==1 and not f2p}
json.dump(out,open(sys.argv[3],'w'),indent=1);print(json.dumps(out,indent=1))
