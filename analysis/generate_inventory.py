"""Run only after reviewed archive contents are final; never hides drift in verification."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def files(root=ROOT):
    return sorted(p for p in root.rglob('*') if p.is_file() and not any(x in {'.git','.validate-work','__pycache__'} for x in p.relative_to(root).parts) and p.relative_to(root).as_posix()!='SOURCE_SHA256.json')
def inventory(root=ROOT):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files(root)}
if __name__=='__main__':
    data=inventory()
    with open(ROOT/'SOURCE_SHA256.json','w',encoding='utf-8',newline='') as f:json.dump(data,f,indent=2);f.write('\n')
    print(f'INVENTORY {len(data)} files')
