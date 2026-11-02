// node harness/run_engine.js [page] [page-tag]
'use strict';
// Bound the heap on the shared machine; a plain node invocation is safe too.
if(!process.execArgv.some(a=>a.startsWith('--max-old-space-size'))){
 const child=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename,...process.argv.slice(2)],{stdio:'inherit'});
 if(child.error)throw child.error;process.exit(child.status===null?1:child.status);
}
const fs=require('fs'),path=require('path'),vm=require('vm'),Module=require('module');
const args=process.argv.slice(2).filter(a=>a!=='--resume'),resume=process.argv.includes('--resume');
const page=path.resolve(args[0]||'app/fixed/index.html'),tag=args[1]||'fixed';
if(!/^[A-Za-z0-9_-]+$/.test(tag))throw Error('Unsafe page tag');
const loader=path.resolve(__dirname,'load_app.js'),mod=new Module(loader,module);mod.filename=loader;mod.paths=module.paths;mod._compile(fs.readFileSync(loader,'utf8').replace("const page = path.resolve(__dirname, '../app/fixed/index.html');",'const page = '+JSON.stringify(page)+';'),loader);
const context=mod.exports,E=context.MAPEngine,manifest=JSON.parse(fs.readFileSync('corpus/manifest.json','utf8')),outdir=path.resolve('app_out',tag);fs.mkdirSync(outdir,{recursive:true});
// PREREG A5 (2026-11-02, post-hoc): RBesT automixfit's AIC depends on the number of draws it is given. The page fits
// its mixture to N stratified predictive draws; N is taken from the oracle's recorded MCMC settings (reference/session.json:
// chains x retained_per_chain = 4 x 20000) so both sides fit the same N. Pages whose fitMixture takes no options ignore it.
const sessionPath=path.resolve('reference','session.json'),session=fs.existsSync(sessionPath)?JSON.parse(fs.readFileSync(sessionPath,'utf8')):null,DRAWS=session?session.mcmc.chains*session.mcmc.retained_per_chain:null;
if(!(Number.isInteger(DRAWS)&&DRAWS>0))throw Error('reference/session.json mcmc chains/retained_per_chain required (fail-closed)');
function rows(data){if(Array.isArray(data))return data;if(!data)return null;let keys=Object.keys(data),first=data[keys[0]];if(!Array.isArray(first))return[data];return first.map((_,i)=>Object.fromEntries(keys.map(k=>[k,data[k][i]])));}
function mixture(m){return{family:m.family,comps:m.comps||m.components,sigma:m.sigma};}
function quantities(m,grid,data){let s=E.summary(m);return{mixture:{family:m.family,components:m.comps,sigma:m.sigma},grid,density:grid.map(x=>E.dmix(m,x)),cdf:grid.map(x=>E.pmix(m,x)),summary:s,quantiles:{'q2.5':E.qmix(m,.025),q50:E.qmix(m,.5),'q97.5':E.qmix(m,.975)},postmix:{new_data:data,mixture:(()=>{let p=E.postmix(m,data);return{family:p.family,components:p.comps,sigma:p.sigma};})()},ess:Object.fromEntries(['moment','morita','elir'].map(method=>[method,E.ess(m,method)]))};}
function finite(x,where='root'){if(typeof x==='number'&&!Number.isFinite(x))throw Error('Non-finite '+where);if(x&&typeof x==='object')for(const[k,v]of Object.entries(x))finite(v,where+'.'+k);}
let ok=0,skipped=0,failed=0,cache=new Map(),started=Date.now();
for(const c of manifest.configurations){let t=Date.now(),result;
 if(resume){let saved=path.join(outdir,c.id+'.json'),refPath=path.resolve('reference',c.id+'.json');if(fs.existsSync(saved)&&!fs.existsSync(refPath)){let old=JSON.parse(fs.readFileSync(saved,'utf8'));if(old.configuration_sha256===c.sha256&&((old.status==='OK'&&old.page?.pageSha256===context.__loader.pageSha256)||old.status==='NO_REFERENCE_DATA')){if(old.status==='OK')ok++;else skipped++;console.log(`${c.id} ${old.status} RESUMED (original ${old.runtime_seconds.toFixed(3)}s; hashes checked)`);continue;}}}
 try{let refPath=path.resolve('reference',c.id+'.json'),ref=fs.existsSync(refPath)?JSON.parse(fs.readFileSync(refPath,'utf8')):null,data=rows(c.source==='2a'?ref?.data:c.data);
 if(!data){result={id:c.id,status:'NO_REFERENCE_DATA',configuration_sha256:c.sha256};skipped++;}
 else if(!E){result={id:c.id,status:'NO_ENGINE',configuration_sha256:c.sha256};failed++;}
 else{const binary=c.family==='binary',options={family:binary?'binomial':'normal',data:data.map(d=>binary?{r:d.r,n:d.n}:{y:d.y,se:d.se??d['y.se']}),sigma:c.sigma||1,priors:c.priors},key=JSON.stringify(options);let computed=cache.get(key);
 if(!computed){let model=E.gMAP(options),mix=E.fitMixture(model,{draws:DRAWS});delete model._nodes;computed={model,mix};cache.set(key,computed);}let{model,mix}=computed;
 const sm=E.summary(mix),newData=binary?{r:12,n:40}:{m:sm.mean+.5*c.sigma,n:40,sigma:c.sigma};let grid=Array.from({length:21},(_,i)=>binary?.025+i*.0475:sm.mean-3*sm.sd+6*sm.sd*i/20);
 let A1;if(data.length<2)A1={applicable:false,reason:'PREREG A1 requires k >= 2'};else{context.__engineStudies=data.map((d,i)=>binary?{trial:String(i),events:d.r,n:d.n}:{trial:String(i),mean:d.y,sd:(d.se??d['y.se'])*Math.sqrt(d.n||50),n:d.n||50});let legacy=vm.runInContext('studies=__engineStudies; '+(binary?'deriveMAPBinary':'deriveMAPContinuous')+'(.8,.95)',context);A1={applicable:true,yi:legacy.yi,vi:legacy.vi,mu:legacy.mu,se:legacy.se_mu,tau2:legacy.tau2,QE:legacy.Q};}
 let A2={status:'NO_REFERENCE_MIXTURE'};
 if(ref?.automixfit){let referenceMix=mixture(ref.automixfit);referenceMix.sigma=c.sigma||1;let refMean=E.summary(referenceMix).mean,refGrid=ref.A2?.MAP?.grid||grid,refData=binary?{r:12,n:40}:{m:refMean+.5*c.sigma,n:40,sigma:c.sigma};A2={MAP:quantities(referenceMix,refGrid,refData),robust:c.robust_weights.map(weight=>({weight,result:quantities(E.robustify(referenceMix,weight,binary?.5:refMean,1,c.sigma||1),refGrid,refData)}))};}
 let pred=model.predictive;result={id:c.id,status:model.convergence.converged?'OK':'ENGINE_NOT_CONVERGED',configuration_sha256:c.sha256,data,priors:c.priors,sigma:c.sigma,A1,A2,B1:{predictive:{mean:pred.mean,sd:pred.sd,'q2.5':pred.q2_5,q50:pred.q50,'q97.5':pred.q97_5},beta:model.beta,tau:model.tau},B2:{mixture:mix,summary:sm,ess_robust_0_2:E.ess(E.robustify(mix,.2,binary?.5:sm.mean,1,c.sigma||1),'morita'),MAP:quantities(mix,grid,newData),robust:c.robust_weights.map(weight=>({weight,result:quantities(E.robustify(mix,weight,binary?.5:sm.mean,1,c.sigma||1),grid,newData)}))},convergence:model.convergence,page:context.__loader,reference_status:ref?.status||'NO_REFERENCE',notes:['Morita and ELIR follow the RBesT 1.12-0 ess() definitions (engine fix 2026-10-31).','B2 mixture: port of RBesT 1.12-0 automixfit on '+DRAWS+' stratified predictive draws (engine fix 2026-11-02, PREREG A5).']};finite(result);if(result.status==='OK')ok++;else failed++;}
 }catch(e){failed++;result={id:c.id,status:'ENGINE_FAILURE',error:e.stack};}
 result.runtime_seconds=(Date.now()-t)/1000;fs.writeFileSync(path.join(outdir,c.id+'.json'),JSON.stringify(result,null,2)+'\n');console.log(`${c.id} ${result.status} ${result.runtime_seconds.toFixed(3)}s${result.error?' '+result.error.split('\n')[0]:''}`);
}
console.log(`TOTAL ${ok}/${manifest.count} OK; ${skipped} NO_REFERENCE_DATA; ${failed} failures; ${((Date.now()-started)/1000).toFixed(3)}s`);process.exitCode=failed||skipped?1:0;
