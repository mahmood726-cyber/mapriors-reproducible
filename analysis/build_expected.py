"""Rebuild expected/paper_values.json from the actual gate summaries (no hand-typed counts). 2026-11-02, PREREG A5/A6.
python build_expected.py <archive_root> [extra_json ...]   (extra files are merged under 'analyses')"""
import json, sys, os
root = sys.argv[1]
FIELDS = ['passed', 'total', 'configurations', 'scopes', 'quantities', 'oracle_failure_count']
p = os.path.join(root, 'expected', 'paper_values.json')
ev = json.load(open(p, encoding='utf-8'))
def pick(tag):
    s = json.load(open(os.path.join(root, 'gate', tag + '_summary.json'), encoding='utf-8'))
    return {k: s[k] for k in FIELDS}
old = pick('fixed_20261031')
if 'fixed_20261031' not in ev:
    assert ev['fixed'] == old, 'archived 31 Oct expected counts differ from the re-gated 31 Oct summary'
assert ev['original'] == pick('original')
ev['fixed_20261031'] = old
ev['fixed'] = pick('fixed')
ev['pins'] = {'original': 'MAPriors master 85a66681 (app/original/index.html)',
              'fixed_20261031': 'allmeta f1000/p36-mapriors 84e5c56 (app/fixed_20261031/index.html)',
              'fixed': 'allmeta f1000/p36-mapriors 9c76449 (app/fixed/index.html); intermediate ebd8d10 27124/28874 superseded (archive 2be263b)'}
ev['headline'] = {k: {'passed': ev[k]['passed'], 'total': ev[k]['total'], 'scope_A': [ev[k]['scopes']['A']['passed'], ev[k]['scopes']['A']['total']],
                      'scope_B': [ev[k]['scopes']['B']['passed'], ev[k]['scopes']['B']['total']], 'oracle_failures': ev[k]['oracle_failure_count'],
                      'source': 'gate/' + k + '_summary.json'} for k in ['original', 'fixed_20261031', 'fixed']}
ev['instructions'] = ('Counts copied by analysis/build_expected.py from gate/{original,fixed_20261031,fixed}_summary.json (actual gate '
                      'output, not edited). original and fixed_20261031 filled 2026-10-31; fixed = pin 9c76449, 2026-11-03 (PREREG A5, A8).')
an = ev.get('analyses', {})
for extra in sys.argv[2:]:
    d = json.load(open(extra, encoding='utf-8'))
    an[d.pop('_key')] = d
if an: ev['analyses'] = an
json.dump(ev, open(p, 'w', encoding='utf-8', newline='\n'), indent=2); open(p, 'a', newline='\n').write('\n')
for k in ['original', 'fixed_20261031', 'fixed']: print(k, ev['headline'][k])
