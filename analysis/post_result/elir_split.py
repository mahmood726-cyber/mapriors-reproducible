import json
rows=json.load(open('third/third_S_X.json'))['results']+json.load(open('third/third_C.json'))['results']
el=[r for r in rows if r['quantity'].endswith('ess.elir')]
beyond=[r for r in el if (r.get('elir_part_beyond_double_range') or 0)>0]
explained=[r for r in el if abs(r['R']-(r['third']-(r.get('elir_part_beyond_double_range') or 0)))<=r['tolerance']]
big=[r for r in beyond if r['elir_part_beyond_double_range']>r['tolerance']]
print('ELIR rows',len(el),'with any part beyond double',len(beyond),'part>tol',len(big),'R == third minus beyond-part (within tol)',len(explained))
rest=[r for r in el if r not in explained]
print('not explained by the beyond-double part:',len(rest))
for r in sorted(rest,key=lambda r:-abs(r['R']-r['third']))[:8]: print(' ',r['config'],r['quantity'],'app',round(r['app'],6),'R',round(r['R'],6),'third',round(r['third'],6),'beyond',r.get('elir_part_beyond_double_range'))
json.dump({'n_elir':len(el),'n_beyond_any':len(beyond),'n_beyond_gt_tol':len(big),'n_R_equals_third_minus_beyond':len(explained),
 'not_explained':[{k:r[k] for k in ('config','quantity','app','R','third')} for r in rest]},open('third/elir_split.json','w'),indent=1)
