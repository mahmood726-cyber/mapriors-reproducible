"""Fresh reference equality, archived outputs against fresh R, optional engine replay."""
import json,os,subprocess,sys,shutil
from pathlib import Path
from checks import deep_compare,check_expected,check_versions,require
ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def run_checks(work,rerun=False):
    work=Path(work).resolve();fresh=work/'reference';manifest=read(ROOT/'corpus/manifest.json');expected=read(ROOT/'expected/paper_values.json');node=os.environ.get('NODE','node')
    require(expected['configurations']==manifest['count']==len(manifest['configurations'])==85,'Corpus/expected count')
    check_versions(read(ROOT/'R/versions.json'),read(fresh/'session.json'))
    deep_compare(read(ROOT/'reference/session.json'),read(fresh/'session.json'))
    failures=[]
    for c in manifest['configurations']:
        try:deep_compare(read(ROOT/'reference'/(c['id']+'.json')),read(fresh/(c['id']+'.json')))
        except (ValueError,OSError) as e:failures.append(c['id']+': '+str(e))
    require(not failures,'Fresh reference differs:\n'+'\n'.join(failures))
    print('FRESH REFERENCE 85/85 exact scientific results',flush=True)
    # 2026-11-02 (PREREG A5): three pins are gated against the FRESH reference: the original page, the 31 Oct fixed
    # pin (allmeta 84e5c56, outputs archived under app_out/fixed_20261031) and the current fixed pin (app_out/fixed).
    for tag in ['original','fixed_20261031','fixed']:
        cmd=[node,'--max-old-space-size=128',str(ROOT/'gate/compare.js'),tag,str(ROOT),str(fresh),str(ROOT/'app_out'/tag),str(work/'gate')]
        r=subprocess.run(cmd,cwd=ROOT);s=read(work/'gate'/(tag+'_summary.json'));require(r.returncode==(0 if s['ok'] else 1),'Gate process failure')
        check_expected(s,expected[tag],tag);print(s['final_line']+'; expected counts match',flush=True)
    if rerun:
        (work/'corpus').mkdir();shutil.copyfile(ROOT/'corpus/manifest.json',work/'corpus/manifest.json')
        r=subprocess.run([node,'--max-old-space-size=128',str(ROOT/'harness/run_engine.js'),str(ROOT/'app/fixed/index.html'),'fixed'],cwd=work);require(r.returncode==0,'Fresh fixed-page runner failed')
        for c in manifest['configurations']:deep_compare(read(ROOT/'app_out/fixed'/(c['id']+'.json')),read(work/'app_out/fixed'/(c['id']+'.json')))
        print('FIXED PAGE REPLAY 85/85 exact scientific results',flush=True)
if __name__=='__main__':
    try:run_checks(sys.argv[1], '--rerun-app' in sys.argv)
    except (ValueError,KeyError,OSError) as e:print('VALIDATION FAIL:',e);sys.exit(1)
