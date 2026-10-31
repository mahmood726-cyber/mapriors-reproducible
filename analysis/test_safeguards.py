"""No R: synthetic planted defects and archive failure gates, never oracle evidence."""
import copy,json,os,subprocess,tempfile,unittest,sys
from pathlib import Path
from generate_inventory import ROOT,inventory
from verify_archive import replay,patch_replay,metadata,verify,pending_fields,check_inventory
from checks import deep_compare,check_expected,check_versions
NODE=os.environ.get('NODE','node')
class Safeguards(unittest.TestCase):
    def rejects(self,fn,*args,**kw):
        with self.assertRaises((ValueError,KeyError,OSError)):fn(*args,**kw)
    def test_inventory(self):
        expected=json.loads((ROOT/'SOURCE_SHA256.json').read_text(encoding='utf-8'));self.assertEqual(expected,inventory())
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x';p.write_bytes(b'x');a=inventory(Path(t));(Path(t)/'SOURCE_SHA256.json').write_text(json.dumps(a),encoding='utf-8',newline='');check_inventory(Path(t));p.write_bytes(b'y');self.rejects(check_inventory,Path(t));p.write_bytes(b'x');p.with_name('extra').write_bytes(b'z');self.rejects(check_inventory,Path(t))
    def test_patch(self):
        patch_replay();a=(ROOT/'app/original/index.html').read_bytes();p=(ROOT/'app/fix.patch').read_bytes()
        self.rejects(replay,a.replace(b'function deriveMAPBinary',b'function changedBinary'),p)
        self.rejects(replay,a,p.replace(b'@@ ',b'@! ',1))
        self.assertNotEqual(replay(a,p),(ROOT/'app/fixed/index.html').read_bytes()+b'drift')
    def test_metadata(self):
        metadata()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'analysis').mkdir()
            for rel in ['.zenodo.json','CITATION.cff','analysis/authors36.json']:(root/rel).write_bytes((ROOT/rel).read_bytes())
            z=json.loads((root/'.zenodo.json').read_text());z['creators'].reverse();(root/'.zenodo.json').write_text(json.dumps(z),encoding='utf-8',newline='');self.rejects(metadata,root)
    def test_exact_comparator(self):
        a={'value':1e-9,'runtime_seconds':1};deep_compare(a,dict(a,runtime_seconds=100))
        for b in [{'value':1e-9+1e-20},{'value':float('nan')},{'value':None},{'value':1e-9,'extra':0}]:self.rejects(deep_compare,a,b)
    def test_version_gate(self):
        pins={'R':'4.6.0','packages':{'RBesT':'1.12-0','metafor':'5.2-1','jsonlite':'2.0.0','rstan':'synthetic','StanHeaders':'synthetic','posterior':'synthetic'}}
        session={'R':'4.6.0','smoke_only':False,'packages':[{'package':k,'version':v} for k,v in pins['packages'].items()]};check_versions(pins,session)
        for key in pins['packages']:
            s=copy.deepcopy(session);next(x for x in s['packages'] if x['package']==key)['version']='wrong';self.rejects(check_versions,pins,s)
        s=copy.deepcopy(session);s['R']='wrong';self.rejects(check_versions,pins,s)
        p=copy.deepcopy(pins);p['packages']['posterior']='TO_FILL';self.rejects(check_versions,p,session)
    def test_expected_counts(self):
        s={'passed':2,'total':2,'configurations':85,'scopes':{'A':{'passed':1,'total':1},'B':{'passed':1,'total':1}},'quantities':{'q':{'passed':2,'total':2}},'oracle_failure_count':0}
        check_expected(s,s,'fixed')
        for key in ['passed','total','configurations','oracle_failure_count']:
            b=copy.deepcopy(s);b[key]+=1;self.rejects(check_expected,b,s,'fixed')
        b=copy.deepcopy(s);b['quantities']={};self.rejects(check_expected,b,s,'fixed')
    def test_tofill_detector(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'README.md').write_text('TO_FILL',encoding='utf-8',newline='');self.assertEqual(pending_fields(root),['README.md']);(root/'README.md').write_text('Complete',encoding='utf-8',newline='');self.assertEqual(pending_fields(root),[])
    def test_node_gate_and_plants(self):
        subprocess.run([NODE,'--max-old-space-size=128',str(ROOT/'gate/selftest.js')],check=True)
        with tempfile.TemporaryDirectory() as t:
            code=r"""const fs=require('fs'),path=require('path'),f=require(process.argv[1]).fixture(85),root=process.argv[2];for(const d of ['corpus','reference','app_out/fixed'])fs.mkdirSync(path.join(root,d),{recursive:true});f.apps.AS.A2.MAP.density[7]=3;f.refs.AS.A2.MAP.density[7]=3;f.manifest.sha256='synthetic';fs.writeFileSync(path.join(root,'corpus/manifest.json'),JSON.stringify(f.manifest));for(const c of f.manifest.configurations){fs.writeFileSync(path.join(root,'reference',c.id+'.json'),JSON.stringify(f.refs[c.id]));fs.writeFileSync(path.join(root,'app_out/fixed',c.id+'.json'),JSON.stringify(f.apps[c.id]));}fs.writeFileSync(path.join(root,'reference/session.json'),JSON.stringify({R:'4.6.0',smoke_only:false,manifest_sha256:'synthetic',packages:Object.entries({RBesT:'1.12-0',metafor:'5.2-1',jsonlite:'2.0.0',rstan:'0.0.1',StanHeaders:'0.0.1',posterior:'0.0.1'}).map(([package,version])=>({package,version}))}));"""
            subprocess.run([NODE,'--max-old-space-size=128','-e',code,str(ROOT/'gate/selftest.js'),t],check=True)
            r=subprocess.run([NODE,'--max-old-space-size=128',str(ROOT/'gate/plant.js'),t],capture_output=True,text=True,encoding='utf-8');self.assertEqual(r.returncode,0,r.stdout[-2000:]+r.stderr)
            result=json.loads((Path(t)/'gate/plant_summary.json').read_text());self.assertEqual(result['status'],'PASS');self.assertEqual([p['detected'] for p in result['plants']],[True]*3)
            pd1=result['plants'][0];self.assertEqual(pd1['index'],7);self.assertEqual(pd1['original_value'],3);self.assertEqual(pd1['perturbed_value'],3*(1+1e-8));self.assertEqual(pd1['target_check'],'A2.MAP.density[7]');self.assertEqual(pd1['failed_checks'],['A2.MAP.density[7]'])
            print('SYNTHETIC PD1/PD2/PD3 3/3 detected (not real oracle evidence)')
if __name__=='__main__':unittest.main(verbosity=2)
