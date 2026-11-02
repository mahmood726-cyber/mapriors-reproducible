// INSTRUMENT (post-hoc analysis, not the gate): exact predictive CDF tables from the page's own quadrature engine.
// usage: node tables.js <page.html> <archive_root> <outdir> [ids...]
'use strict';
if(!process.execArgv.some(a=>a.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path');
const [pagePath,root,outdir,...ids]=process.argv.slice(2);
let html=fs.readFileSync(pagePath,'utf8');
const anchor='return {normalPDF:pdf,';
if(html.split(anchor).length!==2)throw Error('anchor not unique');
html=html.replace(anchor,'return {__latent:latent,__predQuantile:predQuantile,normalPDF:pdf,');
const tmp=path.join(outdir,'_instrument_page.html');fs.mkdirSync(outdir,{recursive:true});fs.writeFileSync(tmp,html);
const Module=require('module'),loader=path.join(root,'harness','load_app.js'),mod=new Module(loader,module);mod.filename=loader;mod.paths=module.paths;
mod._compile(fs.readFileSync(loader,'utf8').replace("const page = path.resolve(__dirname, '../app/fixed/index.html');",'const page = '+JSON.stringify(path.resolve(tmp))+';'),loader);
const E=mod.exports.MAPEngine;
const manifest=JSON.parse(fs.readFileSync(path.join(root,'corpus','manifest.json'),'utf8'));
function rows(data){if(Array.isArray(data))return data;if(!data)return null;let keys=Object.keys(data),first=data[keys[0]];if(!Array.isArray(first))return[data];return first.map((_,i)=>Object.fromEntries(keys.map(k=>[k,data[k][i]])));}
const NG=3001;
for(const c of manifest.configurations){
 if(ids.length&&!ids.includes(c.id))continue;
 if(fs.existsSync(path.join(outdir,c.id+'.json')))continue;
 const refPath=path.join(root,'reference',c.id+'.json');if(!fs.existsSync(refPath))continue;
 const ref=JSON.parse(fs.readFileSync(refPath,'utf8'));if(ref.status!=='OK')continue;
 const t0=Date.now(),data=rows(c.source==='2a'?ref.data:c.data),binary=c.family==='binary';
 const options={family:binary?'binomial':'normal',data:data.map(d=>binary?{r:d.r,n:d.n}:{y:d.y,se:d.se??d['y.se']}),sigma:c.sigma||1,priors:c.priors};
 const model=E.gMAP(options),nodes=model._nodes;
 const lo=E.__predQuantile(nodes,1e-9,false),hi=E.__predQuantile(nodes,1-1e-9,false),x=[],cdf=[];
 for(let i=0;i<NG;i++){const v=lo+(hi-lo)*i/(NG-1);x.push(v);cdf.push(E.__latent(nodes,v));}
 fs.writeFileSync(path.join(outdir,c.id+'.json'),JSON.stringify({id:c.id,family:c.family,binary,sigma:c.sigma||1,latent_scale:binary?'logit':'identity',x,cdf,pred:model.predictive}));
 console.log(c.id,((Date.now()-t0)/1000).toFixed(1)+'s',cdf[0],cdf[NG-1]);
}
