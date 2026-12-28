import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const pkg=process.env.PKG;
const adb=(...args)=>execFileSync('adb',args,{timeout:45000,maxBuffer:12*1024*1024});
const targets=await (await fetch('http://127.0.0.1:9222/json/list')).json();
const target=targets.find(t=>t.type==='page'&&t.url.includes('/assets/www/index.html'))||targets.find(t=>t.type==='page');
if(!target) throw Error('No WebView page target');
const ws=new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
let id=0;const pending=new Map(), exceptions=[];
ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id&&pending.has(d.id)){pending.get(d.id)(d);pending.delete(d.id)}if(d.method==='Runtime.exceptionThrown')exceptions.push(d.params.exceptionDetails.exception?.description||d.params.exceptionDetails.text)};
const send=(method,params={})=>new Promise((resolve,reject)=>{const i=++id;let timer=setTimeout(()=>{pending.delete(i);reject(Error('CDP timeout '+method))},15000);pending.set(i,d=>{clearTimeout(timer);if(d.error)reject(Error(JSON.stringify(d.error)));else resolve(d.result)});ws.send(JSON.stringify({id:i,method,params}))});
const ev=async expression=>{let d=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(d.exceptionDetails)throw Error(d.exceptionDetails.exception?.description||d.exceptionDetails.text);return d.result.value};
const wait=async (expr,ms=10000)=>{for(let i=0;i<ms/200;i++){try{if(await ev(expr))return true}catch{}await sleep(200)}throw Error('Not ready: '+expr)};
const present=s=>ev('!!document.querySelector('+JSON.stringify(s)+')');
const wm=adb('shell','wm','size').toString().trim().match(/(\d+)x(\d+)/g)?.at(-1)?.split('x').map(Number);
if(!wm)throw Error('Cannot determine display size');
const win=adb('shell','dumpsys','window').toString();
const statusMatch=win.match(/(?:type=statusBars|mType=statusBars)[^\n]{0,100}?(?:frame|mFrame)=\[0,0\]\[\d+,(\d+)\]/i);
const y0=statusMatch?Number(statusMatch[1]):wm[0]===1080&&wm[1]===2400?128:NaN;
if(!Number.isFinite(y0))throw Error('Cannot determine WebView top inset');
console.log('NATIVE TOUCH display='+wm.join('x')+' status inset='+y0);
const click=async s=>{
  await wait('!!document.querySelector('+JSON.stringify(s)+')',4000);
  await ev('document.querySelector('+JSON.stringify(s)+').scrollIntoView({block:"center",behavior:"instant"})');
  await sleep(250);
  const r=await ev('(()=>{const e=document.querySelector('+JSON.stringify(s)+');const r=e.getBoundingClientRect();const x=r.x+r.width/2,y=r.y+r.height/2;const top=document.elementFromPoint(x,y);return {x,y,iw:innerWidth,ih:innerHeight,enabled:!e.disabled,w:r.width,h:r.height,hit:e.contains(top),cover:top?.id||top?.className}})()');
  if(!r.enabled||!r.w||!r.h)throw Error('Invisible or disabled '+s);
  if(!r.hit)throw Error('Target obscured '+s+' by '+String(r.cover));
  const scale=wm[0]/r.iw;
  const x=Math.round(r.x*scale),y=Math.round(y0+r.y*scale);
  if(x<0||x>=wm[0]||y<y0||y>=wm[1])throw Error('Target outside device display '+s);
  console.log('TAP '+s+' @ '+x+','+y);
  adb('shell','input','tap',String(x),String(y));await sleep(650);
};
const set=async(s,val)=>{await wait('!!document.querySelector('+JSON.stringify(s)+')');await ev('(()=>{let e=document.querySelector('+JSON.stringify(s)+');let p=e.tagName==="TEXTAREA"?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(p,"value").set.call(e,'+JSON.stringify(val)+');e.dispatchEvent(new Event("input",{bubbles:true}));e.dispatchEvent(new Event("change",{bubbles:true}));e.dispatchEvent(new Event("blur",{bubbles:true}));return true})()');await sleep(400)};
const shot=n=>fs.writeFileSync('results/'+n+'.png',adb('exec-out','screencap','-p'));
const report=[];let bad=0;
async function check(name,fn){try{let v=await fn();if(v!==true)throw Error('Assertion: '+JSON.stringify(v));report.push('PASS '+name);console.log(report.at(-1))}catch(e){bad++;report.push('FAIL '+name+' :: '+String(e).slice(0,350));console.log(report.at(-1));try{shot('failure-'+report.length)}catch{}}}
const home=async()=>{await ev('window.csGoTab("home")');await wait('!!document.querySelector("#cs-home")')};
const tab=async(t,s)=>{await ev('window.csGoTab('+JSON.stringify(t)+')');await wait('!!document.querySelector('+JSON.stringify(s)+')')};
await send('Runtime.enable');await send('Page.enable');
await wait('typeof window.csGoTab==="function" && !!document.getElementById("cs-home")',25000);
await sleep(1800);
if(await present('#cs-fr-no')){
  shot('onboarding-restore');
  await check('00 first launch restore prompt dismissed by touch',async()=>{await click('#cs-fr-no');await wait('!document.getElementById("cs-fr-no")');return true});
}
await sleep(1300);
if(await present('#cs-pn-ok')){
  await check('00a first launch promotion info dismissed by touch',async()=>{await click('#cs-pn-ok');await sleep(300);return !(await present('#cs-pn-ok'))});
}

await check('01 package foreground',()=>adb('shell','dumpsys','activity','activities').toString().split('\n').some(s=>/resumedactivity/i.test(s)&&s.includes(pkg+'/')));
await check('02 actual WebView app assets URL',async()=>String(await ev('location.href')).includes('/assets/www/index.html'));
await check('03 native bridge exists',()=>ev('typeof window.CSNative==="object"'));
await check('04 native installed app version 3.8.16',()=>ev('window.CSNative.appVersion()==="3.8.16"'));
await check('05 clean screen main calculator',()=>present('#cs-hm-room'));
await check('06 clean screen tools',()=>present('#cs-hm-convert'));
await check('07 clean screen projects',()=>present('#cs-hm-jobs'));
await check('08 two quick tool slots',()=>ev('!!document.getElementById("cs-qk-0")&&!!document.getElementById("cs-qk-1")'));
shot('home');
await check('09 navigate calculator by touchscreen',async()=>{await home();await click('#cs-hm-room');await wait('!!document.querySelector(".cs-big-in")',4000);return true});
await check('10 room area input 2 m2 / small-room hint',async()=>{await set('.cs-big-in','2');return present('#cs-res-small')});
shot('small-room');
await check('11 change room area 20 m2 clears small hint',async()=>{await set('.cs-big-in','20');return (await present('.cs-big-in'))&&!(await present('#cs-res-small'))});
await check('12 calculator output not NaN/Infinity',()=>ev('!!document.querySelector(".cs-big-in")&&!/\\b(NaN|Infinity)\\b/.test(document.querySelector("main").innerText)'));
shot('room-20m2');
await check('13 calculator returns to home',async()=>{await home();return present('#cs-home')});
await check('14 tools opens by touch',async()=>{await click('#cs-hm-convert');await wait('!!document.querySelector("#cs-tl-hub")',4000);return true});
for (const [n,tool,sel] of [[15,'conv','.cs-cv-box'],[16,'cable','#cs-cab'],[17,'energy','#cs-en-tarsec'],[18,'duct','#cs-tl-back'],[19,'grill','#cs-tl-back']]){
 await check(n+' tools '+tool+' opens',async()=>{await home();await click('#cs-hm-convert');await click('#cs-tl-'+tool);await wait('!!document.querySelector('+JSON.stringify(sel)+')');shot('tool-'+tool);return !(await present('#cs-tl-hub'))});
 if(tool==='energy'){
  await check('17a electricity tariff actual bundled data',()=>ev('CS_EN_TAR.gross===0.6464&&CS_EN_TAR.net===0.5478&&CS_EN_TAR.from==="2027-01-01"'));
  await check('17b electricity results section exists',()=>present('#cs-en-res'));
 }
}
await check('20 pressure test list launches',async()=>{await home();await click('#cs-hm-convert');await click('#cs-tl-pt');await wait('!!document.querySelector("#cs-pt-new")');shot('pressure-list');return true});
await check('21 create pressure test form',async()=>{await click('#cs-pt-new');return present('#cs-pt-name')});
await check('22 create test with synthetic pressure/temperature',async()=>{await set('#cs-pt-name','CI nitrogen example');await set('#cs-pt-p0','20');await set('#cs-pt-t0','25');await click('#cs-pt-start');await wait('!!document.querySelector("#cs-pt-addr")');shot('pressure-created');return true});
await check('23 add pressure measurement form',async()=>{await click('#cs-pt-addr');return present('#cs-pt-p')});
await check('24 add synthetic pressure reading',async()=>{await set('#cs-pt-p','19.9');await set('#cs-pt-tc','25');await click('#cs-pt-save');return present('#cs-pt-rds')});
await check('25 pressure test graph and log',async()=>{shot('pressure-graph');return (await present('#cs-pt-chart'))&&(await present('#cs-pt-log'))});
await check('26 projects screen reachable',async()=>{await home();await click('#cs-hm-jobs');return !(await present('#cs-home'))});
shot('projects');
await check('27 settings reachable',async()=>{await tab('settings','#cs-settings');return true});
await check('28 backup and restore native UI buttons',()=>ev('!!document.getElementById("cs-st-bsave")&&!!document.getElementById("cs-st-brestore")&&!!document.getElementById("cs-st-brestd")'));
for(const [n,lang] of [[29,'he'],[30,'en'],[31,'ru']]){
 await check(n+' UI language '+lang,async()=>{await tab('settings','#cs-settings');await click('#cs-st-applang-'+lang);await wait('document.getElementById("cs-st-applang-'+lang+'")?.getAttribute("aria-checked")==="true"');shot('settings-'+lang);return ev('document.documentElement.lang==='+JSON.stringify(lang)+'&&document.documentElement.dir'+(lang==='he'?'===':'!==')+'"rtl"')});
}
await check('32 Russian active and LTR',()=>ev('document.documentElement.lang==="ru"&&document.documentElement.dir!=="rtl"'));
await check('33 dark mode toggles',async()=>{await click('#cs-st-theme-dark');return ev('document.documentElement.classList.contains("cs-dark")')});
shot('dark-mode');
await check('34 light mode toggles',async()=>{await click('#cs-st-theme-light');return ev('!document.documentElement.classList.contains("cs-dark")')});
await check('35 PRO screen without making a purchase',async()=>{await tab('pro','#cs-pro');shot('pro');return present('#cs-billing-host')});
await check('36 app persists after Android Home/resume',async()=>{await home();adb('shell','input','keyevent','KEYCODE_HOME');await sleep(1000);adb('shell','monkey','-p',pkg,'-c','android.intent.category.LAUNCHER','1');for(let i=0;i<12;i++){await sleep(600);if(adb('shell','dumpsys','activity','activities').toString().split('\n').some(s=>/resumedactivity/i.test(s)&&s.includes(pkg+'/')))return true}return false});
await check('37 WebView stays responsive after resume',()=>ev('typeof window.csGoTab==="function"'));
await check('38 no uncaught web runtime exceptions',()=>exceptions.length===0);
fs.writeFileSync('results/js-exceptions.json',JSON.stringify(exceptions,null,2));
console.log('TOTAL '+report.length+' PASS '+(report.length-bad)+' FAIL '+bad);
ws.close();process.exitCode=bad?1:0;
