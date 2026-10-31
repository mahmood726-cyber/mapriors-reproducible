// Copies only; never changes fixed output or reference. A baseline must pass before
// a planted failure can be attributed to the defect. Missing oracle => BLOCKED.
'use strict';
if(!process.execArgv.some(x=>x.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path'),cp=require('child_process'),{read}=require('./compare');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..')),gate=path.join(root,'gate'),ref=path.join(root,'reference'),fixed=path.join(root,'app_out/fixed');fs.mkdirSync(gate,{recursive:true});
const summary={status:'BLOCKED',baseline:null,plants:[]};
function run(tag,dir){const out=path.join(gate,'plants'),r=cp.spawnSync(process.execPath,['--max-old-space-size=128',path.join(__dirname,'compare.js'),tag,root,ref,dir,out],{encoding:'utf8',maxBuffer:8*1024*1024});fs.mkdirSync(out,{recursive:true});fs.writeFileSync(path.join(out,tag+'.log'),(r.stdout||'')+(r.stderr||''));return{exit:r.status,summary:read(path.join(out,tag+'_summary.json'))};}
const base=run('baseline',fixed);summary.baseline=base;
const AS=read(path.join(fixed,'AS.json')),R=read(path.join(ref,'AS.json'));
for(const id of ['PD1','PD2','PD3']){const dest=fs.mkdtempSync(path.join(gate,id+'_'));for(const f of fs.readdirSync(fixed))if(f.endsWith('.json')&&!(id==='PD2'&&f==='bin_k3_p0.20_s0.3.json'))fs.copyFileSync(path.join(fixed,f),path.join(dest,f));let planted=false,reason='',index=null,original_value=null,perturbed_value=null;
 if(id==='PD2')planted=fs.existsSync(path.join(fixed,'bin_k3_p0.20_s0.3.json'));
 else if(id==='PD1'&&Array.isArray(AS?.A2?.MAP?.density)&&AS.A2.MAP.density.length>0&&AS.A2.MAP.density.every(Number.isFinite)){const a=structuredClone(AS),density=a.A2.MAP.density;index=density.reduce((best,value,i)=>value>density[best]?i:best,0);original_value=density[index];perturbed_value=original_value*(1+1e-8);density[index]=perturbed_value;fs.writeFileSync(path.join(dest,'AS.json'),JSON.stringify(a));planted=true;}
 else if(id==='PD3'&&Number.isFinite(AS?.B1?.predictive?.mean)&&Number.isFinite(R?.B1?.predictive?.mean?.mcse)&&R.B1.predictive.mean.mcse>0){const a=structuredClone(AS);a.B1.predictive.mean+=5*R.B1.predictive.mean.mcse;fs.writeFileSync(path.join(dest,'AS.json'),JSON.stringify(a));planted=true;}
 else reason='Required AS quantity/reference MCSE absent';
 const r=run(id,dest),failed=Object.entries(r.summary?.quantities||{}).filter(([,v])=>v.passed<v.total).map(([q])=>q),target=id==='PD1'?`A2.MAP.density[${index}]`:id==='PD2'?'Gate.configuration':'B1.predictive.mean';
 const detected=base.exit===0&&planted&&r.exit!==0&&r.exit!==null&&failed.includes(target);summary.plants.push({id,copy:path.relative(root,dest),planted,reason,exit:r.exit,detected,target_check:target,...(id==='PD1'?{index,original_value,perturbed_value}:{}),failed_checks:failed});console.log(`${id}: ${detected?'DETECTED':'BLOCKED/NOT PROVEN'} exit=${r.exit}; failed checks: ${failed.join(', ')}`);
}
summary.status=summary.plants.every(x=>x.detected)?'PASS':'BLOCKED_OR_FAILED';fs.writeFileSync(path.join(gate,'plant_summary.json'),JSON.stringify(summary,null,2)+'\n');process.exitCode=summary.status==='PASS'?0:1;
