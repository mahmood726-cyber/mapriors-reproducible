"""Post-result planted-defect evaluation (disclosed): baseline already fails, so 'gate turns to FAIL' is
vacuous. A plant counts as DETECTED iff its target check(s) pass in the baseline ledger and fail in the
plant ledger, and no non-target check changes status. Reads plant.js's own ledgers; computes nothing new."""
import csv, json, sys
d = sys.argv[1]
def led(n): return {(r['config'], r['quantity']): r for r in csv.DictReader(open(f'{d}/{n}_ledger.csv', encoding='utf-8'))}
base = led('baseline'); out = {}
summ = json.load(open(f'{d}/../plant_summary.json', encoding='utf-8'))
targets = {p['id']: p for p in summ['plants']}
for pd in ['PD1', 'PD2', 'PD3']:
    L = led(pd); keys = set(base) | set(L)
    flipped_to_fail = sorted(k for k in keys if base.get(k, {}).get('pass') == 'true' and L.get(k, {}).get('pass') != 'true')
    flipped_to_pass = sorted(k for k in keys if base.get(k, {}).get('pass') != 'true' and L.get(k, {}).get('pass') == 'true')
    bp = sum(r['pass'] == 'true' for r in base.values()); lp = sum(r['pass'] == 'true' for r in L.values())
    t = targets[pd]['target_check']
    if pd == 'PD2': cfg = 'bin_k3_p0.20_s0.3'; tgt = [k for k in flipped_to_fail if k[0] == cfg]; target_ok = ('bin_k3_p0.20_s0.3', 'Gate.configuration') in flipped_to_fail; others = [k for k in flipped_to_fail if k[0] != cfg]
    else: target_ok = ('AS', t) in flipped_to_fail; others = [k for k in flipped_to_fail if k != ('AS', t)]
    row = {'target_check': t, 'baseline_passed': bp, 'baseline_total': len(base), 'plant_passed': lp, 'plant_total': len(L),
           'n_flipped_pass_to_fail': len(flipped_to_fail), 'n_flipped_fail_to_pass': len(flipped_to_pass),
           'target_flipped': target_ok, 'non_target_flips_outside_planted_config': others[:20],
           'target_rows': [dict(L.get(k, {}), baseline_pass=base.get(k, {}).get('pass')) for k in flipped_to_fail if (pd == 'PD2' and k == ('bin_k3_p0.20_s0.3', 'Gate.configuration')) or (pd != 'PD2' and k == ('AS', t))],
           'detected': target_ok and not flipped_to_pass and not others and lp < bp}
    if pd == 'PD1': row.update({k: targets[pd][k] for k in ['index', 'original_value', 'perturbed_value']})
    out[pd] = row; print(pd, 'detected' if row['detected'] else 'NOT detected', f"baseline {bp}/{len(base)} -> plant {lp}/{len(L)}; flips p->f {len(flipped_to_fail)}, f->p {len(flipped_to_pass)}")
json.dump(out, open(sys.argv[2], 'w'), indent=1)
