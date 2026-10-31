// Node 24; built-ins only. Manager launches after the heavy-job gate.
'use strict';
const fs=require('node:fs'),path=require('node:path'),net=require('node:net');
const {spawn,spawnSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const {createHash}=require('node:crypto');
const root=path.resolve(__dirname,'..'),page=path.join(root,'allmeta/mapriors/index.html');
const reference=path.join(root,'validation/reference/AS.json');
const hash=b=>createHash('sha256').update(b).digest('hex');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function readRows(){
 if(!fs.existsSync(reference)) throw Error('Required validation/reference/AS.json absent; refusing to launch Edge.');
 const d=JSON.parse(fs.readFileSync(reference,'utf8')).data;
 const rows=Array.isArray(d)?d:d&&Array.isArray(d.r)&&Array.isArray(d.n)&&d.r.length===d.n.length?d.r.map((r,i)=>({r,n:d.n[i]})):null;
 if(!rows||rows.length!==8||rows.some(d=>!Number.isInteger(d.r)||!Number.isInteger(d.n)||d.n<=0||d.r<0||d.r>d.n)) throw Error('AS data must contain eight valid integer r/n rows.');
 return rows.map((d,i)=>({trial:`AS study ${i+1}`,events:d.r,n:d.n}));
}
async function freePort(){const s=net.createServer();await new Promise((r,j)=>{s.once('error',j);s.listen(0,'127.0.0.1',r);});const port=s.address().port;await new Promise(r=>s.close(r));return port;}
class CDP{
 constructor(ws){this.ws=ws;this.id=0;this.pending=new Map();ws.addEventListener('message',e=>{const m=JSON.parse(e.data),p=this.pending.get(m.id);if(p){clearTimeout(p.timer);this.pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result);}});ws.addEventListener('close',()=>{for(const p of this.pending.values()){clearTimeout(p.timer);p.reject(Error('CDP disconnected'));}this.pending.clear();});}
 send(method,params={}){return new Promise((resolve,reject)=>{const id=++this.id,timer=setTimeout(()=>{this.pending.delete(id);reject(Error('CDP timeout: '+method));},30000);this.pending.set(id,{resolve,reject,timer});this.ws.send(JSON.stringify({id,method,params}));});}
 async evaluate(expression){const r=await this.send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
}
async function until(fn,ms,label){const end=Date.now()+ms;while(Date.now()<end){const v=await fn();if(v)return v;await sleep(250);}throw Error('Timed out: '+label);}
async function main(){
 const args=process.argv.slice(2);if(args.some(a=>a!=='--dry-check'))throw Error('Usage: node figures/capture.js [--dry-check]');
 const bytes=fs.readFileSync(page),rows=readRows(),referenceHash=hash(fs.readFileSync(reference));
 // Preflight never launches a process or opens a socket, even if AS becomes available.
 if(args.includes('--dry-check')){console.log('Preflight OK: eight AS rows; page SHA256 '+hash(bytes)+'; no browser launched.');return;}
 if(Number(process.versions.node.split('.')[0])<24)throw Error('Node 24 or newer required');
 const port=await freePort(),edge=process.env.EDGE||'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
 const flags=['--headless=new',`--remote-debugging-port=${port}`,'--remote-debugging-address=127.0.0.1',`--user-data-dir=${path.join(__dirname,'.edge-profile')}`,'--window-size=1400,1000','--force-device-scale-factor=2','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--host-resolver-rules=MAP * ~NOTFOUND','about:blank'];
 let child,cdp,launchError,closed=false,interrupted=false;
 const interrupt=()=>{interrupted=true;};process.on('SIGINT',interrupt);process.on('SIGTERM',interrupt);
 try{
  child=spawn(edge,flags,{stdio:'ignore',windowsHide:true});child.once('error',e=>{launchError=e;});child.once('exit',()=>{closed=true;});
  const targets=await until(async()=>{if(launchError)throw launchError;if(closed||interrupted)throw Error('Browser stopped/interrupted');try{const r=await fetch(`http://127.0.0.1:${port}/json/list`,{signal:AbortSignal.timeout(1000)});return r.ok?await r.json():null;}catch{return null;}},30000,'local CDP startup');
  const target=targets.find(t=>t.type==='page');if(!target)throw Error('No page target');
  const ws=new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('WebSocket timeout')),10000);ws.addEventListener('open',()=>{clearTimeout(t);resolve();},{once:true});ws.addEventListener('error',()=>{clearTimeout(t);reject(Error('WebSocket error'));},{once:true});});cdp=new CDP(ws);
  const version=await cdp.send('Browser.getVersion');await cdp.send('Page.enable');await cdp.send('Network.enable');
  await cdp.send('Network.setBlockedURLs',{urls:['http://*','https://*','ws://*','wss://*']});
  await cdp.send('Emulation.setDeviceMetricsOverride',{width:1400,height:1000,deviceScaleFactor:2,mobile:false});
  const url=pathToFileURL(page).href;await cdp.send('Page.navigate',{url});
  await until(()=>cdp.evaluate(`location.href===${JSON.stringify(url)} && document.readyState==='complete' && typeof clearAll==='function'`),30000,'fixed page load');
  await cdp.evaluate(`(()=>{
   const set=(id,value,event='change')=>{const e=document.getElementById(id);if(!e)throw Error('Missing '+id);e.value=value;e.dispatchEvent(new Event(event,{bubbles:true}));};
   set('endpointType','binary');clearAll();for(const row of ${JSON.stringify(rows)})addRow(row);
   set('engineMode','model');set('engineTau','1');set('engineBetaMean','0');set('engineBetaSD','2');set('confLevel','0.95');set('wSlider','20','input');
   const b=document.getElementById('runBtn');if(b.disabled)throw Error('Derive disabled');b.click();
  })()`);
  await until(async()=>{if(interrupted||closed)throw Error('Capture interrupted or Edge exited');return cdp.evaluate(`(()=>{const t=document.getElementById('metricsGrid').innerText;if(t.includes('NOT converged'))throw Error('Quadrature NOT converged');return /Quadrature converged at order/.test(t)&&!document.getElementById('runBtn').disabled;})()`);},20*60*1000,'displayed convergence');
  const record=await cdp.evaluate(`(async()=>{
   const hidden=[];
   for(const selector of ['#tutorialOverlay','#tutorialBox','.tutorial-tooltip'])for(const e of document.querySelectorAll(selector))if(e.getClientRects().length&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility!=='hidden'){hidden.push({selector,reason:'tutorial overlay',text:e.innerText});e.style.display='none';}
   window.scrollTo(0,0);await document.fonts.ready;await Promise.all(document.getAnimations().filter(a=>a.effect?.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
   const el=id=>{const e=document.getElementById(id);if(!e)throw Error('Missing '+id);return e;};
   const box=e=>{const r=e.getBoundingClientRect();if(!r.width||!r.height)throw Error('Invisible capture element');return{x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height};};
   const union=es=>{const b=es.map(box),x=Math.floor(Math.min(...b.map(r=>r.x))),y=Math.floor(Math.min(...b.map(r=>r.y)));return{x,y,width:Math.ceil(Math.max(...b.map(r=>r.x+r.width)))-x,height:Math.ceil(Math.max(...b.map(r=>r.y+r.height)))-y,scale:1};};
   const ids=['metricsGrid','densityLegend','essContent','interpContent'];
   return{device_scale:devicePixelRatio,hidden_items:hidden,text:Object.fromEntries(ids.map(id=>[id,el(id).innerText])),clips:{Figure1A:union([el('endpointType').closest('.card'),el('dataCard'),el('engineMode').closest('.card'),el('wSlider').closest('.card'),el('runBtn')]),Figure1B:union([el('metricsGrid').previousElementSibling,el('metricsGrid'),el('densityPlot'),el('densityLegend'),el('essContent').closest('.card')])}};
  })()`);
  if(record.device_scale!==2)throw Error('Unexpected device scale');
  if(hash(fs.readFileSync(page))!==hash(bytes)||hash(fs.readFileSync(reference))!==referenceHash)throw Error('Inputs changed during capture');
  Object.assign(record,{schema_version:1,captured_at:new Date().toISOString(),page:'allmeta/mapriors/index.html',page_sha256:hash(bytes),reference_sha256:referenceHash,edge_version:version,data:rows,settings:{endpoint:'binary',tau_scale:1,beta_mean:0,beta_sd:2,vague_weight:.2,confidence:.95}});
  fs.mkdirSync(path.join(__dirname,'raw'),{recursive:true});record.png_sha256={};
  for(const[name,clip]of Object.entries(record.clips)){if(interrupted)throw Error('Capture interrupted');const shot=await cdp.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,fromSurface:true,clip});const png=Buffer.from(shot.data,'base64');fs.writeFileSync(path.join(__dirname,'raw',name+'.png'),png);record.png_sha256[name]=hash(png);}
  fs.writeFileSync(path.join(__dirname,'capture_record.json'),JSON.stringify(record,null,2)+'\n','utf8');
  const facts=JSON.parse(fs.readFileSync(path.join(__dirname,'legends_facts.json'),'utf8'));Object.assign(facts,{capture_status:'captured',edge_version:version,device_scale:record.device_scale,hidden_items:record.hidden_items,page_sha256:record.page_sha256});fs.writeFileSync(path.join(__dirname,'legends_facts.json'),JSON.stringify(facts,null,2)+'\n','utf8');
  console.log('Captured panels; run check_figures.py, then totif.py.');
 }finally{
  if(child?.pid){
   const mem=spawnSync('powershell.exe',['-NoProfile','-NonInteractive','-Command',`(Get-Process -Id ${child.pid} -ErrorAction Stop).PeakWorkingSet64`],{encoding:'utf8',windowsHide:true});console.log('Edge parent peak working set (bytes): '+(mem.status===0?mem.stdout.trim():'unavailable'));
   const killed=spawnSync('taskkill.exe',['/PID',String(child.pid),'/T','/F'],{encoding:'utf8',windowsHide:true});if(killed.status!==0&&!closed){child.kill();console.error('Edge tree cleanup failed: '+killed.stderr);process.exitCode=1;}
  }
  cdp?.ws.close();process.removeListener('SIGINT',interrupt);process.removeListener('SIGTERM',interrupt);
 }
}
main().catch(e=>{console.error(e.stack);process.exitCode=1;});
