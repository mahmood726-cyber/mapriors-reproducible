"""Check actual innerText against B1/B2 (page-fitted mixtures, not A2 oracle mixtures).
--plant changes one captured number in memory, never the evidence file.
"""
import argparse
import copy
import hashlib
import json
import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
BASE = Path(__file__).resolve().parent
NUMBER = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'

def displayed_pairs(record, engine):
    if engine.get('id') != 'AS' or engine.get('status') != 'OK':
        raise ValueError('AS engine output is unavailable or not OK')
    if not engine['convergence']['converged']:
        raise ValueError('Engine did not converge')
    text = record['text']
    if 'Quadrature converged at order' not in text['metricsGrid'] or 'NOT converged' in text['metricsGrid']:
        raise ValueError('Displayed results do not report convergence')
    robust = [r['result'] for r in engine['B2']['robust'] if r['weight'] == 0.2]
    if len(robust) != 1:
        raise ValueError('Expected exactly one B2 robust weight 0.2')
    pairs = []
    def row(source, label, values):
        pattern = re.escape(label) + r'\s+' + r'\s+'.join('('+NUMBER+')' for _ in values)
        matches = list(re.finditer(pattern, source))
        if len(matches) != 1:
            raise ValueError('Missing/ambiguous displayed row: '+label)
        for i, (actual, expected) in enumerate(zip(matches[0].groups(), values)):
            pairs.append((f'{label}[{i}]', actual, expected))
    def quantities(q):
        return [q['summary']['mean'], q['summary']['sd'], q['quantiles']['q2.5'], q['quantiles']['q97.5']]
    b1, b2 = engine['B1'], engine['B2']
    row(text['metricsGrid'], 'Predictive (quadrature)', [b1['predictive'][k] for k in ('mean','sd','q2.5','q97.5')])
    row(text['metricsGrid'], 'MAP mixture', quantities(b2['MAP']))
    row(text['metricsGrid'], 'Robust mixture', quantities(robust[0]))
    for label, q in [('MAP', b2['MAP']), ('Robust', robust[0])]:
        row(text['essContent'], label, [q['ess'][k] for k in ('moment','morita','elir')])
    for label, values in [('beta posterior mean / SD:', [b1['beta']['mean'],b1['beta']['sd']]), ('tau mean / median:', [b1['tau']['mean'],b1['tau']['median']])]:
        m = re.search(re.escape(label)+r'\s*('+NUMBER+r')\s*/\s*('+NUMBER+')', text['metricsGrid'])
        if not m:
            raise ValueError('Missing '+label)
        pairs.extend((f'{label}[{i}]', a, e) for i,(a,e) in enumerate(zip(m.groups(),values)))
    m = re.search(r'Quadrature converged at order (\d+) \(change ('+NUMBER+r')\)', text['metricsGrid'])
    if not m:
        raise ValueError('Missing convergence numbers')
    pairs.extend([('quadrature order',m[1],engine['convergence']['order']),('quadrature change',m[2],engine['convergence']['relativeChange'])])
    m = re.search(r'fitted MAP \((\d+) components\)', text['densityLegend'])
    if not m:
        raise ValueError('Missing density legend component count')
    pairs.append(('mixture component count',m[1],len(b2['MAP']['mixture']['components'])))
    for label, q in [('MAP mixture', b2['MAP']), ('Robust mixture', robust[0])]:
        m = re.search(re.escape(label)+r':\s*(\[[^\n]*?\])', text['interpContent'])
        if not m:
            raise ValueError('Missing displayed mixture components: '+label)
        components = json.loads(m[1], parse_float=str, parse_int=str)
        expected = q['mixture']['components']
        if len(components) != len(expected):
            raise ValueError('Component count differs: '+label)
        for i,(actual,wanted) in enumerate(zip(components,expected)):
            if actual.keys() != wanted.keys():
                raise ValueError('Component fields differ: '+label)
            for key in wanted:
                pairs.append((f'{label} component {i}.{key}',actual[key],wanted[key]))
    return pairs

def equal_at_precision(actual, expected):
    try:
        a, e = Decimal(actual), Decimal(str(expected))
        if not a.is_finite() or not e.is_finite():
            return False
        # Half a unit in the last printed decimal place; avoids binary tie artifacts.
        unit = Decimal(1).scaleb(a.as_tuple().exponent)
        return abs(a-e) <= unit/2
    except (InvalidOperation, ValueError):
        return False

def compare(record, engine, plant=False):
    record = copy.deepcopy(record)
    if plant:
        pattern = r'(MAP mixture\s+)('+NUMBER+')'
        def changed(m):
            # Preserve six significant digits, but move well outside rounding tolerance.
            return m[1] + format(float(m[2])+1, '.6g')
        record['text']['metricsGrid'], count = re.subn(pattern, changed, record['text']['metricsGrid'], count=1)
        if count != 1:
            raise ValueError('Cannot plant: MAP mean missing')
    pairs = displayed_pairs(record, engine)
    failed = [(name,a,e) for name,a,e in pairs if not equal_at_precision(a,e)]
    return pairs, failed

def verify_provenance(record, engine):
    if record['page_sha256'] != engine['page']['pageSha256']:
        raise ValueError('Captured page differs from engine-output page')
    page = BASE.parent / 'allmeta/mapriors/index.html'
    if hashlib.sha256(page.read_bytes()).hexdigest() != record['page_sha256']:
        raise ValueError('Capture is stale: current page SHA256 differs')
    ref = BASE.parent / 'validation/reference/AS.json'
    if hashlib.sha256(ref.read_bytes()).hexdigest() != record['reference_sha256']:
        raise ValueError('Capture reference SHA256 differs')
    expected = [{'trial': f'AS study {i+1}', 'events': d['r'], 'n': d['n']} for i,d in enumerate(engine['data'])]
    if len(expected) != 8 or record['data'] != expected:
        raise ValueError('Captured AS rows differ from engine input')
    if record['settings'] != dict(endpoint='binary',tau_scale=1,beta_mean=0,beta_sd=2,vague_weight=.2,confidence=.95):
        raise ValueError('Unexpected captured settings')
    for name in ('Figure1A','Figure1B'):
        if hashlib.sha256((BASE/'raw'/f'{name}.png').read_bytes()).hexdigest() != record['png_sha256'][name]:
            raise ValueError('PNG hash mismatch: '+name)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plant', action='store_true')
    args = parser.parse_args()
    try:
        record = json.loads((BASE/'capture_record.json').read_text(encoding='utf-8'))
        engine = json.loads((BASE.parent/'validation/app_out/fixed/AS.json').read_text(encoding='utf-8'))
        verify_provenance(record, engine)
        pairs, failed = compare(record, engine, args.plant)
        print(f'{len(pairs)-len(failed)}/{len(pairs)} displayed numbers match'+(' (planted MAP mean)' if args.plant else ''))
        for name,actual,expected in failed:
            print(f'FAIL {name}: displayed={actual}, engine={expected}')
        return 1 if failed else 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'FAIL: {exc}')
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
