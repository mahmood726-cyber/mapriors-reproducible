'use strict';
// Root-cause instrument for cont_k10_m5_s0.0 (7 Nov 2026). Not the gate. usage: node x1_node.js <page.html> <archive_root> <id> <outdir>
if(!process.execArgv.some(a=>a.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=256',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path'),Module=require('module');
const [pagePath,root,id,outdir]=process.argv.slice(2);
let html=fs.readFileSync(pagePath,'utf8');const anchor='return {normalPDF:pdf,';if(html.split(anchor).length!==2)throw Error('anchor');
html=html.replace(anchor,'return {__pd:predictiveDraws,__emN:emNormal,__emB:emBeta,normalPDF:pdf,');
const tmp=path.join(outdir,'_x1_page.html');fs.writeFileSync(tmp,html);
const loader=path.join(root,'harness','load_app.js'),mod=new Module(loader,module);mod.filename=loader;mod.paths=module.paths;
mod._compile(fs.readFileSync(loader,'utf8').replace("const page = path.resolve(__dirname, '../app/fixed/index.html');",'const page = '+JSON.stringify(path.resolve(tmp))+';'),loader);
const E=mod.exports.MAPEngine,man=JSON.parse(fs.readFileSync(path.join(root,'corpus','manifest.json'),'utf8')),c=man.configurations.find(x=>x.id===id);
const rows=d=>d.y.map((y,i)=>({y,se:d.se[i]}));const opts={family:'normal',data:rows(c.data),sigma:c.sigma,priors:c.priors};const model=E.gMAP(opts);
const N=80000;
function fitOn(x,label){const cand=[];let best;for(let K=1;K<=4;K++){const f=E.__emN(x,K),aic=-2*f.lli+6*f.df;cand.push({K,lli:f.lli,iter:f.iterations,aic,comps:f.comps});if(!best||aic<best.aic)best={K,aic,comps:f.comps};}
 const mix={family:'normal',comps:best.comps,sigma:c.sigma},s=E.summary(mix),ess=E.ess(E.robustify(mix,.2,s.mean,1,c.sigma),'morita');
 const row={label,K:best.K,ess,cand};console.log(label,'K',best.K,'ESS',ess.toFixed(4),cand.map(q=>q.K+':'+q.lli.toFixed(3)+'/'+q.iter).join(' '));return row;}
const out={id,runs:[]};
const x36=Array.from(E.__pd(model,N,36));fs.writeFileSync(path.join(outdir,'pagedraws_'+id+'.txt'),x36.map(v=>v.toPrecision(17)).join('\n')+'\n');
out.runs.push(fitOn(x36,'page_seed36'));
for(const f of fs.readdirSync(outdir).filter(f=>f.startsWith('e2draws_')&&f.endsWith('.txt')))out.runs.push(fitOn(fs.readFileSync(path.join(outdir,f),'utf8').trim().split('\n').map(Number),'port_on_'+f));
if(!process.env.NOSEEDS)for(const s of [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16])out.runs.push(fitOn(Array.from(E.__pd(model,N,s)),'page_seed'+s));
fs.writeFileSync(path.join(outdir,'x1_node_'+id+'.json'),JSON.stringify(out));
