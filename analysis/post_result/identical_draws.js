'use strict';
// Identical-draws check of the port on B2 failing configurations (7 Nov 2026, post hoc, not the gate). node x2_node.js <page.html> <archive_root> <outdir> <ids...>
if(!process.execArgv.some(a=>a.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=256',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path'),Module=require('module');
const [pagePath,root,outdir,...ids]=process.argv.slice(2);
let html=fs.readFileSync(pagePath,'utf8');const anchor='return {normalPDF:pdf,';if(html.split(anchor).length!==2)throw Error('anchor');
html=html.replace(anchor,'return {__pd:predictiveDraws,__emN:emNormal,__emB:emBeta,normalPDF:pdf,');
const tmp=path.join(outdir,'_x2_page.html');fs.writeFileSync(tmp,html);
const loader=path.join(root,'harness','load_app.js'),mod=new Module(loader,module);mod.filename=loader;mod.paths=module.paths;
mod._compile(fs.readFileSync(loader,'utf8').replace("const page = path.resolve(__dirname, '../app/fixed/index.html');",'const page = '+JSON.stringify(path.resolve(tmp))+';'),loader);
const E=mod.exports.MAPEngine,man=JSON.parse(fs.readFileSync(path.join(root,'corpus','manifest.json'),'utf8'));
function rows(data){if(Array.isArray(data))return data;let keys=Object.keys(data),first=data[keys[0]];if(!Array.isArray(first))return[data];return first.map((_,i)=>Object.fromEntries(keys.map(k=>[k,data[k][i]])));}
const N=80000,all={};
for(const id of ids){const c=man.configurations.find(x=>x.id===id),binary=c.family==='binary',data=rows(c.data);
 const model=E.gMAP({family:binary?'binomial':'normal',data:data.map(d=>binary?{r:d.r,n:d.n}:{y:d.y,se:d.se??d['y.se']}),sigma:c.sigma||1,priors:c.priors});
 const x=Array.from(E.__pd(model,N,36));fs.writeFileSync(path.join(outdir,'pagedraws_'+id+'.txt'),x.map(v=>v.toPrecision(17)).join('\n')+'\n');
 const cand=[];let best;for(let K=1;K<=4;K++){const f=binary?E.__emB(x,K):E.__emN(x,K),aic=-2*f.lli+6*f.df;cand.push({K,lli:f.lli,iter:f.iterations});if(!best||aic<best.aic)best={K,aic,comps:f.comps};}
 const mix={family:binary?'beta':'normal',comps:best.comps,sigma:c.sigma||1},s=E.summary(mix),ess=E.ess(E.robustify(mix,.2,binary?.5:s.mean,1,c.sigma||1),'morita');
 all[id]={binary,sigma:c.sigma||1,K:best.K,ess,cand,comps:best.comps};console.log(id,'K',best.K,'ESS',ess.toFixed(5),cand.map(q=>q.K+':'+q.lli.toFixed(3)+'/'+q.iter).join(' '));
 fs.writeFileSync(path.join(outdir,'x2_node.json'),JSON.stringify(all));}
