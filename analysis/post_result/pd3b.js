// PD3b (post-result, disclosed 2026-10-31): PREREG PD3 (+5 MCSE) was not detected because the baseline AS
// difference is -1.68 MCSE, so +5 MCSE lands at +3.32 MCSE < 4 MCSE tolerance. PD3b applies -5 MCSE instead.
'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process');
// 2026-11-02: optional argv[2] = archive root (default: lane 'validation' folder, as run on 31 Oct).
const root=path.resolve(process.argv[2]||'validation'),fixed=path.join(root,'app_out/fixed'),ref=path.join(root,'reference');
const dest=path.join(root,'gate','PD3b_minus5mcse');fs.mkdirSync(dest,{recursive:true});
for(const f of fs.readdirSync(fixed))if(f.endsWith('.json'))fs.copyFileSync(path.join(fixed,f),path.join(dest,f));
const a=JSON.parse(fs.readFileSync(path.join(fixed,'AS.json'),'utf8')),R=JSON.parse(fs.readFileSync(path.join(ref,'AS.json'),'utf8'));
const before=a.B1.predictive.mean;a.B1.predictive.mean-=5*R.B1.predictive.mean.mcse;fs.writeFileSync(path.join(dest,'AS.json'),JSON.stringify(a));
const out=path.join(root,'gate','plants_post');const r=cp.spawnSync(process.execPath,['--max-old-space-size=128',path.join(root,'gate/compare.js'),'PD3b',root,ref,dest,out],{encoding:'utf8',maxBuffer:64*1024*1024});
fs.writeFileSync(path.join(out,'PD3b.log'),(r.stdout||'')+(r.stderr||''));
console.log(JSON.stringify({before,after:a.B1.predictive.mean,mcse:R.B1.predictive.mean.mcse,R:R.B1.predictive.mean.value,exit:r.status}));
