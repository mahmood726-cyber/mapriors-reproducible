/* Original page adapter; no MAPEngine or fixed-page numerical code is used.
 * Uses load_app's complete document-order scripts and documented DOM-init suppressions.
 * A1 = page legacy REML for k>=2. B1 predictive = page N(mu,map_var):
 * binary response moments integrate expit(theta) numerically; continuous uses N directly.
 * Quantiles transform the page's own normalQuantile; tau mean=median=sqrt(tau2),
 * beta mean=mu, sd=se_mu. B2 uses these predictive moments and page ess_robust.
 * A2 cannot accept an identical R beta/normal mixture: components/density/cdf/postmix
 * and unsupported ESS methods are NOT_PRODUCED. Page ESS morita counterparts and
 * continuous MAP/robust_mu/robust_se summaries are mapped without correction.
 * Binary robust_mu/robust_se are logit-scale, so no response-summary counterpart.
 * Raw page results are retained. k=1 is refused by the page UI: every quantity
 * NOT_PRODUCED, without invoking the otherwise callable internal derive function.
 */
'use strict';
if(!process.execArgv.some(x=>x.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename,...process.argv.slice(2)],{stdio:'inherit'});process.exit(r.status??1);}
const fs=require('fs'),path=require('path'),vm=require('vm'),Module=require('module');
const root=path.resolve(process.argv[2]||path.join(__dirname,'..')),page=path.resolve(process.argv[3]||'app/original/index.html');
const loader=path.join(__dirname,'load_app.js'),mod=new Module(loader,module);mod.filename=loader;mod.paths=module.paths;mod._compile(fs.readFileSync(loader,'utf8').replace("const page = path.resolve(__dirname, '../app/fixed/index.html');",'const page = '+JSON.stringify(page)+';'),loader);
const ctx=mod.exports,manifest=JSON.parse(fs.readFileSync(path.join(root,'corpus/manifest.json'),'utf8')),out=path.join(root,'app_out/original'),NP='NOT_PRODUCED';fs.mkdirSync(out,{recursive:true});
function rows(d){if(Array.isArray(d))return d;if(!d)return null;const keys=Object.keys(d),v=d[keys[0]];return Array.isArray(v)?v.map((_,i)=>Object.fromEntries(keys.map(k=>[k,d[k][i]]))):[d];}
function emptyMix(){return{mixture:NP,grid:NP,density:Array(21).fill(NP),cdf:Array(21).fill(NP),summary:{mean:NP,sd:NP},quantiles:{'q2.5':NP,q50:NP,'q97.5':NP},postmix:{mixture:NP},ess:{moment:NP,morita:NP,elir:NP}};}
function prediction(mu,sd,binary){let mean=mu,variance=sd*sd;const expit=x=>1/(1+Math.exp(-x));if(binary){let m=0,m2=0;const n=12000,h=24/n;for(let i=0;i<=n;i++){const z=-12+i*h,p=expit(mu+sd*z),w=(i===0||i===n?1:i%2?4:2)*Math.exp(-z*z/2)/Math.sqrt(2*Math.PI);m+=w*p;m2+=w*p*p;}mean=m*h/3;variance=Math.max(0,m2*h/3-mean*mean);}const q=p=>{const x=mu+sd*ctx.normalQuantile(p);return binary?expit(x):x;};return{mean,sd:Math.sqrt(variance),'q2.5':q(.025),q50:q(.5),'q97.5':q(.975)};}
let counts={};for(const c of manifest.configurations){let result={id:c.id,configuration_sha256:c.sha256,status:'OK',page:ctx.__loader,A1:{applicable:true,mu:NP,se:NP,tau2:NP,QE:NP},A2:{MAP:emptyMix(),robust:[.1,.2,.5].map(weight=>({weight,result:emptyMix()}))},B1:{predictive:{mean:NP,sd:NP,'q2.5':NP,q50:NP,'q97.5':NP},tau:{mean:NP,median:NP},beta:{mean:NP,sd:NP}},B2:{summary:{mean:NP,sd:NP},ess_robust_0_2:NP}};
 try{const rp=path.join(root,'reference',c.id+'.json'),ref=fs.existsSync(rp)?JSON.parse(fs.readFileSync(rp,'utf8')):null,data=rows(c.source==='2a'?ref?.data:c.data);if(!data)result.status='NO_REFERENCE_DATA';else if(data.length<2){result.A1.applicable=false;result.reason='Original page refuses studies.length < 2';}else{const binary=c.family==='binary';ctx.__studies=data.map((d,i)=>binary?{trial:String(i),events:d.r,n:d.n}:{trial:String(i),mean:d.y,sd:d.se*Math.sqrt(d.n||50),n:d.n||50});const derive=w=>vm.runInContext('studies=__studies; '+(binary?'deriveMAPBinary':'deriveMAPContinuous')+'('+(1-w)+',.95)',ctx);const r=derive(.2);result.data=data;result.legacy=r;result.A1={applicable:true,mu:r.mu,se:r.se_mu,tau2:r.tau2,QE:r.Q};result.B1={predictive:prediction(r.mu,Math.sqrt(r.map_var),binary),tau:{mean:Math.sqrt(r.tau2),median:Math.sqrt(r.tau2)},beta:{mean:r.mu,sd:r.se_mu}};result.B2={summary:{mean:result.B1.predictive.mean,sd:result.B1.predictive.sd},ess_robust_0_2:r.ess_robust};result.A2.MAP.ess.morita=r.ess_map;if(!binary)result.A2.MAP.summary={mean:r.map_mu,sd:r.map_se};for(const item of result.A2.robust){const rr=derive(item.weight);item.result.ess.morita=rr.ess_robust;if(!binary)item.result.summary={mean:rr.robust_mu,sd:rr.robust_se};}}
 }catch(e){result.status='ADAPTER_FAILURE';result.error=e.stack;}
 counts[result.status]=(counts[result.status]||0)+1;fs.writeFileSync(path.join(out,c.id+'.json'),JSON.stringify(result,null,2)+'\n');console.log(c.id+' '+result.status);
}console.log(JSON.stringify(counts));process.exitCode=counts.NO_REFERENCE_DATA||counts.ADAPTER_FAILURE?1:0;
