// PREREG section 3 is authoritative. No quantities inferred solely from app keys.
'use strict';
if(require.main===module&&!process.execArgv.some(x=>x.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path');
const finite=x=>typeof x==='number'&&Number.isFinite(x);
function evaluate(manifest,refs,apps,{expectedCount=85,session=null,checkSession=false,versionPins=null}={}){
 const ledger=[],oracleFailures=[],issues=[];let configurations=0;
 function control(id,q,ok,reason){ledger.push({config:id,scope:'A',quantity:'Gate.'+q,app:ok?1:0,R:1,mcse:null,tolerance:0,diff:ok?0:1,pass:!!ok,reason:ok?'':reason});if(!ok)issues.push(id+': '+reason);}
 function check(id,scope,q,a,r,t,mcse=null){const valid=finite(a)&&finite(r)&&finite(t)&&t>=0&&(mcse===null||(finite(mcse)&&mcse>=0)),diff=valid?Math.abs(a-r):null;ledger.push({config:id,scope,quantity:q,app:a??null,R:r??null,mcse,tolerance:finite(t)?t:null,diff,pass:valid&&diff<=t,normalised_difference:valid?diff/Math.max(1,Math.abs(r)):null,tolerance_ratio:valid?(t===0?(diff===0?0:Infinity):diff/t):null});}
 const configs=manifest.configurations||[];
 control('*','manifest',manifest.count===expectedCount&&configs.length===expectedCount&&new Set(configs.map(c=>c.id)).size===expectedCount,'Manifest count/unique IDs mismatch');
 if(checkSession){const pk=Object.fromEntries((session?.packages||[]).map(x=>[x.package,x.version]));control('*','versions',session?.R==='4.6.0'&&pk.RBesT==='1.12-0'&&pk.metafor==='5.2-1'&&pk.jsonlite==='2.0.0'&&['rstan','StanHeaders','posterior'].every(p=>typeof pk[p]==='string'&&/^[0-9]+(?:[.-][0-9]+)*$/.test(pk[p]))&&session.smoke_only===false&&session.manifest_sha256===manifest.sha256&&(!versionPins||(versionPins.R===session.R&&Object.entries(versionPins.packages||{}).every(([p,v])=>pk[p]===v))),'Missing/mismatched reference session versions, manifest or smoke flag');}
 for(const c of configs){const id=c.id,r=refs[id],a=apps[id];if(r&&a)configurations++;
 control(id,'configuration',!!r&&!!a,'Missing reference or app configuration');
 control(id,'identity',r?.id===id&&a?.id===id&&r?.configuration_sha256===c.sha256&&a?.configuration_sha256===c.sha256,'Configuration identity/hash mismatch');
 if(r?.status==='ORACLE_FAILURE')oracleFailures.push({id,error:r.error,diagnostics:r.diagnostics});
 control(id,'reference_status',r?.status==='OK'&&r?.smoke_only!==true,'Reference '+(r?.status||'MISSING'));
 control(id,'app_status',a?.status==='OK','App '+(a?.status||'MISSING'));
 const k=c.generator?.k||(Array.isArray(c.data?.n)?c.data.n.length:null)||(Array.isArray(c.data?.y)?c.data.y.length:null)||(Array.isArray(r?.data)?r.data.length:null)||(Array.isArray(r?.data?.study)?r.data.study.length:null);
 const applicable=k===1?false:true;
 control(id,'A1_applicability',r?.A1?.applicable===applicable&&a?.A1?.applicable===applicable,'A1 applicability missing/mismatched');
 if(applicable)for(const q of ['mu','se','tau2','QE']){const v=r?.A1?.[q];check(id,'A','A1.'+q,a?.A1?.[q],v,(q==='QE'?1e-9:1e-8)*Math.max(1,Math.abs(v)));}
 function mix(label,rr,aa){
  control(id,'A2.'+label+'.grid',Array.isArray(rr?.grid)&&rr.grid.length===21&&Array.isArray(aa?.grid)&&aa.grid.length===21&&rr.grid.every((v,i)=>finite(v)&&aa.grid[i]===v),'Missing/mismatched evaluation grid');
  function scalar(q,av,rv,t=1e-9){check(id,'A','A2.'+label+'.'+q,av,rv,t*Math.max(1,Math.abs(rv)));}
  function components(q,rm,am){const keys=c.family==='binary'?['w','a','b']:['w','m','s'];let rc=rm?.components,ac=am?.components;
   control(id,'A2.'+label+'.'+q+'.schema',Array.isArray(rc)&&rc.length>0&&Array.isArray(ac)&&ac.length===rc.length&&rm.family===(c.family==='binary'?'beta':'normal')&&am.family===rm.family,'Missing/mismatched mixture components');
   for(let j=0;j<Math.max(1,rc?.length||0);j++)for(const key of keys)scalar(q+'.components['+j+'].'+key,ac?.[j]?.[key],rc?.[j]?.[key]);
   if(c.family!=='binary')scalar(q+'.sigma',am?.sigma,rm?.sigma);
  }
  components('mixture',rr?.mixture,aa?.mixture);components('postmix.mixture',rr?.postmix?.mixture,aa?.postmix?.mixture);
  for(const q of ['density','cdf']){control(id,'A2.'+label+'.'+q+'.length',rr?.[q]?.length===21&&aa?.[q]?.length===21,'Expected 21 '+q+' values');for(let j=0;j<21;j++)scalar(q+'['+j+']',aa?.[q]?.[j],rr?.[q]?.[j]);}
  for(const q of ['mean','sd'])scalar('summary.'+q,aa?.summary?.[q],rr?.summary?.[q]);
  for(const q of ['q2.5','q50','q97.5'])scalar('quantiles.'+q,aa?.quantiles?.[q],rr?.quantiles?.[q],1e-7);
  for(const [q,t]of Object.entries({moment:1e-9,morita:1e-4,elir:1e-6}))scalar('ess.'+q,aa?.ess?.[q],rr?.ess?.[q],t);
 }
 mix('MAP',r?.A2?.MAP,a?.A2?.MAP);
 for(const w of [.1,.2,.5]){const rs=r?.A2?.robust?.filter(x=>x.weight===w)||[],as=a?.A2?.robust?.filter(x=>x.weight===w)||[];control(id,'robust.'+w,rs.length===1&&as.length===1,'Missing/duplicate robust weight '+w);mix('robust.'+w,rs[0]?.result,as[0]?.result);}
 for(const[group,qs]of Object.entries({predictive:['mean','sd','q2.5','q50','q97.5'],tau:['mean','median'],beta:['mean','sd']}))for(const q of qs){const v=r?.B1?.[group]?.[q];check(id,'B','B1.'+group+'.'+q,a?.B1?.[group]?.[q],v?.value,finite(v?.mcse)&&v.mcse>=0?4*v.mcse+1e-6*Math.max(1,Math.abs(v.value)):NaN,v?.mcse??NaN);}
 const rm=r?.A2?.MAP?.summary,mcse=r?.B1?.predictive?.mean?.mcse,ess=r?.A2?.robust?.find(x=>x.weight===.2)?.result?.ess?.morita;
 check(id,'B','B2.mean',a?.B2?.summary?.mean,rm?.mean,finite(mcse)&&mcse>=0&&finite(rm?.sd)&&rm.sd>0?4*mcse+.01*rm.sd:NaN,mcse??NaN);
 check(id,'B','B2.sd',a?.B2?.summary?.sd,rm?.sd,rm?.sd>0?.05*Math.abs(rm.sd):NaN);
 check(id,'B','B2.ess_robust_0_2',a?.B2?.ess_robust_0_2,ess,ess>0?.10*Math.abs(ess):NaN);
 }
 const scopes={},quantities={};for(const row of ledger){for(const [dest,key]of [[scopes,row.scope],[quantities,row.quantity]]){const x=dest[key]||(dest[key]={passed:0,total:0,max_normalised_difference:0,max_tolerance_ratio:0});x.total++;x.passed+=+row.pass;if(row.normalised_difference!=null)x.max_normalised_difference=Math.max(x.max_normalised_difference,row.normalised_difference);if(row.tolerance_ratio!=null)x.max_tolerance_ratio=Math.max(x.max_tolerance_ratio,row.tolerance_ratio);}}
 const passed=ledger.filter(x=>x.pass).length,total=ledger.length;
 return {passed,total,ok:passed===total,configurations,expected_configurations:expectedCount,scopes,quantities,oracle_failures:oracleFailures,oracle_failure_count:oracleFailures.length,issues,ledger};
}
function read(p){try{return JSON.parse(fs.readFileSync(p,'utf8'));}catch{return null;}}
function run(tag,root=path.resolve(__dirname,'..'),refdir=path.join(root,'reference'),appdir=path.join(root,'app_out',tag),outdir=path.join(root,'gate')){
 if(!/^[\w-]+$/.test(tag))throw Error('Unsafe tag');const manifest=read(path.join(root,'corpus/manifest.json'))||{},refs={},apps={};for(const c of manifest.configurations||[]){refs[c.id]=read(path.join(refdir,c.id+'.json'));apps[c.id]=read(path.join(appdir,c.id+'.json'));}
 const result=evaluate(manifest,refs,apps,{checkSession:true,session:read(path.join(refdir,'session.json')),versionPins:read(path.join(root,'R/versions.json'))});
 fs.mkdirSync(outdir,{recursive:true});const csv=x=>'"'+String(x??'').replaceAll('"','""')+'"',keys=['config','scope','quantity','app','R','mcse','tolerance','diff','pass'];fs.writeFileSync(path.join(outdir,tag+'_ledger.csv'),keys.join(',')+'\n'+result.ledger.map(r=>keys.map(k=>csv(r[k])).join(',')).join('\n')+'\n');
 for(const[k,v]of Object.entries(result.quantities))console.log(`${tag} ${k}: ${v.passed}/${v.total}; max normalised difference ${v.max_normalised_difference}`);
 for(const x of result.oracle_failures)console.log('ORACLE_FAILURE '+x.id+': '+(x.error||'diagnostics failed'));
 const A=result.scopes.A||{passed:0,total:0},B=result.scopes.B||{passed:0,total:0};result.final_line=`${tag.toUpperCase()}: scope A ${A.passed}/${A.total}, scope B ${B.passed}/${B.total}, total ${result.passed}/${result.total} checks pass (configurations ${result.configurations}/85)`;
 const {ledger,...summary}=result;fs.writeFileSync(path.join(outdir,tag+'_summary.json'),JSON.stringify(summary,(_k,v)=>typeof v==='number'&&!Number.isFinite(v)?String(v):v,2)+'\n');console.log(result.final_line);return result;
}
module.exports={evaluate,run,read};
if(require.main===module){const[tag='fixed',root,ref,app,out]=process.argv.slice(2);process.exitCode=run(tag,root&&path.resolve(root),ref&&path.resolve(ref),app&&path.resolve(app),out&&path.resolve(out)).ok?0:1;}
