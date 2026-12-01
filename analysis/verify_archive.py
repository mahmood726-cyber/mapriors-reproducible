"""Fail-closed inventory, snapshots, Python unified-patch replay, placeholders.
--skeleton permits documented TO_FILL only; it never means release-ready.
"""
import hashlib,json,re,sys
from pathlib import Path
from generate_inventory import ROOT,inventory,files

def require(ok,message):
    if not ok:raise ValueError(message)
def replay(original,patch):
    src=original.splitlines(keepends=True);lines=patch.splitlines(keepends=True)
    require(lines[:2]==[b'--- a/index.html\n',b'+++ b/index.html\n'],'Patch headers')
    out=[];pos=0;i=2;hunks=0
    while i<len(lines):
        m=re.fullmatch(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\r\n]*\r?\n',lines[i]);require(m is not None,'Patch hunk header')
        start=int(m[1])-1;oldn=int(m[2] or b'1');newn=int(m[4] or b'1');require(start>=pos,'Overlapping hunk')
        out.extend(src[pos:start]);pos=start;i+=1;old=0;new=0
        require(len(out)==int(m[3])-1,'Patch destination offset')
        while i<len(lines) and not lines[i].startswith(b'@@ '):
            line=lines[i];kind=line[:1];body=line[1:];require(kind in (b' ',b'-',b'+'),'Unsupported patch line')
            if kind in (b' ',b'-'):
                require(pos<len(src) and src[pos]==body,'Patch source/context mismatch');pos+=1;old+=1
            if kind in (b' ',b'+'):out.append(body);new+=1
            i+=1
        require((old,new)==(oldn,newn),'Patch hunk lengths');hunks+=1
    require(hunks>0,'Empty patch');out.extend(src[pos:]);return b''.join(out)
def patch_replay(root=ROOT):
    a=(root/'app/original/index.html').read_bytes();b=(root/'app/fixed/index.html').read_bytes()
    require(replay(a,(root/'app/fix.patch').read_bytes())==b,'Patch replay not byte-identical');return hashlib.sha256(b).hexdigest()
def metadata(root=ROOT):
    z=json.loads((root/'.zenodo.json').read_text(encoding='utf-8'));a=json.loads((root/'analysis/authors36.json').read_text(encoding='utf-8'));order=['MA','IA','IMM','LK','AW']
    require([p['name'] for p in z['creators']]==[a['people'][k]['name'] for k in order],'Author names/order')
    require(z['creators'][0].get('orcid')==a['people']['MA']['orcid'] and all('orcid' not in p for p in z['creators'][1:]),'ORCID must be MA only')
    require(z['version']=='1.0.0' and 'doi' not in z and '<ALLMETA' not in json.dumps(z) and any(r.get('identifier')=='10.5281/zenodo.24515927' and r.get('scheme')=='doi' for r in z.get('related_identifiers',[])),'Release metadata: version 1.0.0, no archive doi, allmeta v1.10.0 DOI')
    cff=(root/'CITATION.cff').read_text(encoding='utf-8');require('<ALLMETA' not in cff and 'v1.10.0' in cff and '10.5281/zenodo.24515927' in cff,'CITATION allmeta v1.10.0 / DOI')
    positions=[cff.find(json.dumps(a['people'][k]['name'])) for k in order];require(all(p>=0 for p in positions) and positions==sorted(positions),'CITATION names/order')
    require(cff.count('orcid:')==1 and a['people']['MA']['orcid'] in cff,'CITATION ORCID')
def pending_fields(root=ROOT):
    pending=[]
    for rel in ['expected/paper_values.json','R/versions.json','README.md','reference/README.md']:
        p=root/rel
        if p.exists() and 'TO_FILL' in p.read_text(encoding='utf-8'):pending.append(rel)
    return pending
def check_inventory(root=ROOT):
    expected=json.loads((root/'SOURCE_SHA256.json').read_text(encoding='utf-8'))
    actual=inventory(root);require(actual==expected,'SHA-256 inventory mismatch');return actual
def verify(root=ROOT,skeleton=False):
    actual=check_inventory(root)
    for rel,digest in json.loads((root/'app/app-sha256.json').read_text(encoding='utf-8')).items():require(hashlib.sha256((root/'app'/rel).read_bytes()).hexdigest()==digest,'App hash '+rel)
    require(hashlib.sha256((root/'PREREG.md').read_bytes()).hexdigest()==(root/'PREREG.sha256').read_text().split()[0],'PREREG hash')
    digest=patch_replay(root);metadata(root)
    # Tool source contains the detector token itself; scan completion artifacts only.
    pending=pending_fields(root)
    require(skeleton or not pending,'TO_FILL remains: '+', '.join(pending))
    if not skeleton:
        manifest=json.loads((root/'corpus/manifest.json').read_text(encoding='utf-8'));require(manifest['count']==len(manifest['configurations'])==85,'Manifest count')
        for c in manifest['configurations']:
            for folder in ['reference','app_out/original','app_out/fixed']:require((root/folder/(c['id']+'.json')).is_file(),'Missing '+folder+'/'+c['id'])
        require((root/'reference/session.json').is_file(),'Missing reference session')
    print(f'{"SKELETON" if skeleton else "ARCHIVE"} PASS: {len(actual)} hashes; patch byte identity {digest}; pending={pending}')
if __name__=='__main__':
    try:verify(skeleton='--skeleton' in sys.argv)
    except (ValueError,KeyError,OSError) as e:print('ARCHIVE FAIL:',e);sys.exit(1)
