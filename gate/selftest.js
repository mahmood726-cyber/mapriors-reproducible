// Synthetic fixtures only: never research evidence. expectedCount=3 is API-only.
'use strict';
if(require.main===module&&!process.execArgv.some(x=>x.startsWith('--max-old-space-size'))){const r=require('child_process').spawnSync(process.execPath,['--max-old-space-size=128',__filename],{stdio:'inherit'});process.exit(r.status??1);}
const assert=require('assert'),{evaluate}=require('./compare');
const clone=x=>structuredClone(x);
function fixture(n=3){
 const configurations=Array.from({length:n},(_,i)=>({id:i===0?'AS':i===1?'bin_k3_p0.20_s0.3':'synthetic_'+i,sha256:'synthetic_'+i,family:'binary',generator:{k:3},robust_weights:[.1,.2,.5]}));
 const manifest={count:n,configurations},refs={},apps={};
 const mixture={family:'beta',components:[{w:1,a:2,b:3}]},m={mixture,grid:Array.from({length:21},(_,i)=>.025+i*.0475),density:Array(21).fill(2),cdf:Array(21).fill(.5),summary:{mean:.4,sd:.2},quantiles:{'q2.5':.1,q50:.4,'q97.5':.8},postmix:{mixture},ess:{moment:5,morita:5,elir:5}};
 for(const c of configurations){let b={predictive:{mean:.4,sd:.2,'q2.5':.1,q50:.4,'q97.5':.8},tau:{mean:.1,median:.1},beta:{mean:0,sd:1}};const a={id:c.id,configuration_sha256:c.sha256,status:'OK',A1:{applicable:true,mu:0,se:1,tau2:0,QE:1},A2:{MAP:clone(m),robust:[.1,.2,.5].map(weight=>({weight,result:clone(m)}))},B1:clone(b),B2:{summary:{mean:.4,sd:.2},ess_robust_0_2:5}};apps[c.id]=a;const r=clone(a);for(const group of Object.values(r.B1))for(const q of Object.keys(group))group[q]={value:group[q],mcse:.01};refs[c.id]=r;}
 return{manifest,refs,apps};
}
function tests(){let count=0;function test(name,fn){fn();count++;console.log('PASS '+name);}function run(f){return evaluate(f.manifest,f.refs,f.apps,{expectedCount:3});}function fresh(){return fixture();}
 test('identical 3-config pair passes',()=>assert(run(fresh()).ok));
 test('PREREG max(1,abs(R)): 2e-9 relative change at 1e-9 PASSES',()=>{let f=fresh();f.refs.AS.A2.MAP.density[0]=1e-9;f.apps.AS.A2.MAP.density[0]=1e-9*(1+2e-9);assert(run(f).ok);});
 test('2e-9 absolute change at 1e-9 fails',()=>{let f=fresh();f.refs.AS.A2.MAP.density[0]=1e-9;f.apps.AS.A2.MAP.density[0]=3e-9;assert(!run(f).ok);});
 // Amendment A1: max(1,abs(R)) hides a relative perturbation in the tiny tail, but not at the density peak.
 for(const value of [3.0,1e-5])test('A1: 1e-8 relative perturbation at '+value+' '+(value>1?'fails':'passes'),()=>{let f=fresh();f.refs.AS.A2.MAP.density[7]=value;f.apps.AS.A2.MAP.density[7]=value*(1+1e-8);const r=run(f);assert.equal(r.ok,value<1);assert.equal(r.quantities['A2.MAP.density[7]'].passed,value>1?2:3);});
 test('missing quantity fails',()=>{let f=fresh();delete f.apps.AS.A2.MAP.ess.elir;assert(!run(f).ok);});
 test('NaN fails',()=>{let f=fresh();f.apps.AS.B1.beta.mean=NaN;assert(!run(f).ok);});
 test('dropped configuration fails',()=>{let f=fresh();delete f.apps.AS;assert(!run(f).ok);});
 for(const shift of [3.9,4.1])test('B1 '+shift+' MCSE '+(shift<4?'passes':'fails'),()=>{let f=fresh();f.apps.AS.B1.predictive.mean+=shift*.01;assert.equal(run(f).ok,shift<4);});
 test('production requires 85, never fixture override',()=>{let f=fresh();assert(!evaluate(f.manifest,f.refs,f.apps).ok);});
 test('oracle failures counted separately',()=>{let f=fresh();f.refs.AS.status='ORACLE_FAILURE';const r=run(f);assert(!r.ok);assert.equal(r.oracle_failure_count,1);assert.equal(r.oracle_failures[0].id,'AS');});
 test('missing reference quantity cannot remove check',()=>{let f=fresh();delete f.refs.AS.B1.beta.sd;assert(!run(f).ok);});
 test('negative/missing MCSE fails',()=>{for(const v of [-1,null,NaN]){let f=fresh();f.refs.AS.B1.beta.sd.mcse=v;assert(!run(f).ok);}});
 test('B2 boundaries',()=>{for(const [key,delta]of [['sd',.01001],['mean',.04201]]){let f=fresh();f.apps.AS.B2.summary[key]+=delta;assert(!run(f).ok);}let f=fresh();f.apps.AS.B2.ess_robust_0_2=5.501;assert(!run(f).ok);});
 test('all A1 and A2 preregistered tolerance boundaries',()=>{
  const cases=[['A1','mu',1e-8],['A1','se',1e-8],['A1','tau2',1e-8],['A1','QE',1e-9],['A2.MAP.summary','mean',1e-9],['A2.MAP.quantiles','q50',1e-7],['A2.MAP.ess','moment',1e-9],['A2.MAP.ess','morita',1e-4],['A2.MAP.ess','elir',1e-6],['A2.MAP.mixture.components.0','a',1e-9],['A2.MAP.postmix.mixture.components.0','w',1e-9]];
  for(const [parent,key,t]of cases)for(const scale of [.99,1.01]){let f=fresh(),a=f.apps.AS,r=f.refs.AS;for(const p of parent.split('.')){a=a[p];r=r[p];}a[key]=r[key]+scale*t*Math.max(1,Math.abs(r[key]));assert.equal(run(f).ok,scale<1,parent+'.'+key+' '+scale);}
 });
 console.log(`SELFTEST ${count}/${count} PASS; Amendment A1 peak/tail perturbations verified.`);return count;
}
module.exports={fixture,tests};if(require.main===module)tests();
