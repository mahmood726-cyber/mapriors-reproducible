'use strict';
if(!process.execArgv.some(a=>a.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path'),Module=require('module');
const [pagePath,root,id,N,outdir]=process.argv.slice(2);
let html=fs.readFileSync(pagePath,'utf8');const anchor='return {normalPDF:pdf,';if(html.split(anchor).length!==2)throw Error('anchor');
html=html.replace(' // EM_mnmm',' (globalThis.__dbg=globalThis.__dbg||[]).push({p:p.slice(),mu:mu.slice(),sd:cv.map(Math.sqrt),nu:nu.slice(),iter});//');html=html.replace('while(iter<250){','while(iter<(globalThis.__MSMAX??250)){');if(!html.includes('__dbg'))throw Error('dbg anchor');html=html.replace(anchor,'return {__pd:predictiveDraws,__emN:emNormal,__emB:emBeta,__knn:rbKnn,normalPDF:pdf,');
const tmp=path.join(outdir,'_dbg_page.html');fs.writeFileSync(tmp,html);
const loader=path.join(root,'harness','load_app.js'),mod=new Module(loader,module);mod.filename=loader;mod.paths=module.paths;
mod._compile(fs.readFileSync(loader,'utf8').replace("const page = path.resolve(__dirname, '../app/fixed/index.html');",'const page = '+JSON.stringify(path.resolve(tmp))+';'),loader);
const E=mod.exports.MAPEngine,man=JSON.parse(fs.readFileSync(path.join(root,'corpus','manifest.json'),'utf8')),c=man.configurations.find(x=>x.id===id);
const rows=d=>d.y.map((y,i)=>({y,se:d.se[i]}));const model=E.gMAP({family:'normal',data:rows(c.data),sigma:c.sigma,priors:c.priors});
const x=E.__pd(model,+N,36);fs.writeFileSync(path.join(outdir,'draws_'+id+'_'+N+'.txt'),Array.from(x,v=>v.toPrecision(17)).join('\n')+'\n');
const X=Array.from(x);for(const m of [0,1,2,3,10,40]){mod.exports.__MSMAX=m;mod.exports.__dbg=[];E.__emN(X,2);const g=mod.exports.__dbg[0];console.log('JS msmm2 maxit',m,'p',g.p.map(v=>v.toFixed(8)).join(' '),'mu',g.mu.map(v=>v.toFixed(8)).join(' '),'sd',g.sd.map(v=>v.toFixed(8)).join(' '),'iter',g.iter);}
mod.exports.__MSMAX=undefined;
const out={};for(let K=1;K<=4;K++){const f=E.__emN(Array.from(x),K);out[K]={lli:f.lli,iterations:f.iterations,comps:f.comps,aic:-2*f.lli+6*f.df};const g=mod.exports.__dbg[mod.exports.__dbg.length-1];console.log('JS msmm Nc',K,'p',g.p.map(v=>v.toFixed(6)).join(' '),'mu',g.mu.map(v=>v.toFixed(6)).join(' '),'sd',g.sd.map(v=>v.toFixed(6)).join(' '),'nu',g.nu.map(v=>v.toFixed(4)).join(' '),'niter',g.iter);console.log('JS Nc',K,'lli',f.lli.toFixed(6),'iter',f.iterations,JSON.stringify(f.comps.map(c=>[+c.w.toFixed(6),+c.m.toFixed(6),+c.s.toFixed(6)])));}
fs.writeFileSync(path.join(outdir,'js_'+id+'_'+N+'.json'),JSON.stringify(out));
