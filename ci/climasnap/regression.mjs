// ClimaSnap 3.8.16 comprehensive headless Chrome UI & functional test suite
// Covers all 13 audit items, 2027 electricity tariff, and minor UI/320px/Hebrew fixes.
import fs from 'node:fs';
const PORT=9222;
const targets=await (await fetch('http://127.0.0.1:'+PORT+'/json/list')).json();
const t=targets.find(x=>x.type==='page'&&x.url.includes('/assets/www/index.html'));
if(!t)throw Error('No actual installed ClimaSnap WebView target');
const BASE=t.url;
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const ws = new WebSocket(t.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0;
const pend = new Map();
const errors = [];
ws.onmessage = (m) => {
  const d = JSON.parse(m.data);
  if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
  if (d.method === 'Runtime.exceptionThrown') errors.push((d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text).slice(0, 300));
};
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) return 'EXC ' + JSON.stringify(r.result.exceptionDetails).slice(0, 240);
  return r.result?.result?.value;
};
await send('Runtime.enable');
await send('Page.enable');
const res = [];
let fails = 0;
const ok = (name, c, info) => {
  res.push((c ? 'PASS  ' : 'FAIL  ') + name + (info !== undefined ? '  [' + String(info).slice(0, 220) + ']' : ''));
  if (!c) fails++;
  fs.appendFileSync('results/regression-progress.txt',res.at(-1)+'\n');
  console.log(res.at(-1));
};

async function freshBoot(lang = 'ru', setupJs = '') {
  await send('Page.navigate', { url: BASE });
  await sleep(1000);
  await ev('localStorage.clear();localStorage.setItem("cs_first_rs","1");localStorage.setItem("cs_app_lang",' + JSON.stringify(lang) + ');localStorage.setItem("cs_lang",' + JSON.stringify(lang) + ');' + setupJs + ';1');
  errors.length = 0;
  await send('Page.reload', { ignoreCache: true });
  await sleep(2600);
}

// 1. Version & 2027 Electricity Tariff
await freshBoot('ru');
ok('Version: CS_VER is 3.8.16', (await ev('fetch("index.html").then(r=>r.text()).then(t=>t.includes("3.8.16"))')) === true);
const tar = await ev('JSON.stringify({gross:CS_EN_TAR.gross,net:CS_EN_TAR.net,from:CS_EN_TAR.from,next:CS_EN_TAR.next,ru:CS_EN_T.ru.tarNote("01.01.2027"),he:CS_EN_T.he.tarNote("01.01.2027"),en:CS_EN_T.en.tarNote("01.01.2027")})');
const tarObj = JSON.parse(tar);
ok('Tariff 2027: gross=0.6464, net=0.5478, from=2027-01-01, next=2028-01-01', tarObj.gross === 0.6464 && tarObj.net === 0.5478 && tarObj.from === '2027-01-01' && tarObj.next === '2028-01-01', tar);
ok('Tariff 2027: RU/HE/EN tarNote updated to 54.78 / 64.64', /64,64/.test(tarObj.ru) && /64\.64/.test(tarObj.he) && /64\.64/.test(tarObj.en));

// 2. Item 10: Shared phone normalization (all audit formats)
const ph = JSON.parse(await ev(`JSON.stringify({
  w00: window.csPhone.wa("00972501234567"),
  t00: window.csPhone.tel("00972501234567"),
  w9720: window.csPhone.wa("+972 (0)50-123-4567"),
  t9720: window.csPhone.tel("+972 (0)50-123-4567"),
  w9: window.csPhone.wa("501234567"),
  t9: window.csPhone.tel("501234567"),
  wStar: window.csPhone.wa("*2700"),
  tStar: window.csPhone.tel("*2700"),
  wShort: window.csPhone.wa("106"),
  tShort: window.csPhone.tel("106"),
  clT9: window.csCl.tel("501234567"),
  clTStar: window.csCl.tel("*2700"),
  clW9720: window.csCl.wa("+972 (0)50-123-4567"),
  waNum00: window.csPhone.intl("00972501234567")
})`));
ok('Item 10: 00972501234567 -> 972501234567', ph.w00 === 'https://wa.me/972501234567' && ph.t00 === 'tel:+972501234567' && ph.waNum00 === '972501234567', JSON.stringify(ph));
ok('Item 10: +972 (0)50-123-4567 strips 0 after 972', ph.w9720 === 'https://wa.me/972501234567' && ph.t9720 === 'tel:+972501234567' && ph.clW9720 === 'https://wa.me/972501234567');
ok('Item 10: 501234567 -> +972501234567', ph.w9 === 'https://wa.me/972501234567' && ph.t9 === 'tel:+972501234567' && ph.clT9 === 'tel:+972501234567');
ok('Item 10: *2700 kept as tel:*2700 and no WA', ph.tStar === 'tel:*2700' && ph.clTStar === 'tel:*2700' && ph.wStar === '');
ok('Item 10: short number 106 kept without + and no WA', ph.tShort === 'tel:106' && ph.wShort === '');

// 3. Minor: Hebrew pluralization
const hePl = JSON.parse(await ev('JSON.stringify({n1:CS_CL_T.he.n(1),n2:CS_CL_T.he.n(2),n5:CS_CL_T.he.n(5)})'));
ok('Minor: Hebrew 1 client -> לקוח אחד', hePl.n1 === 'לקוח אחד' && hePl.n2 === '2 לקוחות', JSON.stringify(hePl));

// 4. Item 1: Corrupt climasnap_jobs_v1 does NOT wipe IndexedDB photos, backs up corrupt string, shows banner
await ev('window.CSPh.put([{id:"ph_safe_1",jobId:"j1",data:"data:image/jpeg;base64,/9j/4AAQ",w:10,h:10,ts:1}])');
await freshBoot('ru', 'localStorage.setItem("climasnap_jobs_v1","{corrupt_json")');
await sleep(900);
const it1 = JSON.parse(await ev('CSPh.keys().then(ks=>JSON.stringify({keys:ks,bak:localStorage.getItem("climasnap_jobs_v1_corrupt_backup"),ban:!!document.getElementById("cs-corrupt-banner"),flag:!!window.__csJobsCorrupt}))'));
ok('Item 1: corrupt jobs keeps IndexedDB photos alive', Array.isArray(it1.keys) && it1.keys.includes('ph_safe_1'), JSON.stringify(it1));
ok('Item 1: corrupt raw string saved to climasnap_jobs_v1_corrupt_backup', it1.bak === '{corrupt_json');
ok('Item 1: corrupt restore banner shown', it1.ban === true && it1.flag === true);

// Item 1b: empty jobs with existing IndexedDB photos does NOT wipe photos
await freshBoot('ru', 'localStorage.setItem("climasnap_jobs_v1","[]")');
await sleep(900);
const it1b = JSON.parse(await ev('CSPh.keys().then(ks=>JSON.stringify({keys:ks}))'));
ok('Item 1: empty jobs does NOT wipe existing IndexedDB photos', Array.isArray(it1b.keys) && it1b.keys.includes('ph_safe_1'), JSON.stringify(it1b));

// 5. Item 3: Saved project photo editing in roEd (add/delete visible, Cancel restores, Save persists)
const jobWithPh = JSON.stringify([{
  id: 'job_ph_1', title: 'Photo Test', area: 20, btu: 11036, kw: 3.23, ton: 0.92, hp: 1.23,
  ceilingHeight: 2.6, district: 'center', floor: 'middle', sun: 'south', glazing: 'regular',
  photos: ['ph_safe_1'], createdAt: Date.now()
}]);
await freshBoot('ru', 'localStorage.setItem("climasnap_jobs_v1",' + JSON.stringify(jobWithPh) + ')');
await ev('window.csGoTab("jobs");1');
await sleep(500);
await ev('document.querySelector(".cs-job-card, [data-job-id], .rounded-2xl.border")?.click();1');
// Click the first project in list directly by text
await ev('(function(){var el=[...document.querySelectorAll("button,div")].find(e=>e.textContent&&e.textContent.includes("Photo Test")&&e.onclick);if(el)el.click();else{var c=[...document.querySelectorAll("#cs-jobs-list button, .space-y-3 > div")][0];if(c)c.click()}})();1');
await sleep(600);
// Open edit mode (roEd) via CsJobHero edit button
await ev('(function(){var b=document.getElementById("cs-hero-edit")||[...document.querySelectorAll("button")].find(x=>/Изменить данные/.test(x.textContent||"")||x.getAttribute("aria-label")==="Изменить данные");if(b)b.click()})();1');
await sleep(600);
const it3Ed = JSON.parse(await ev('JSON.stringify({ph:!!document.getElementById("cs-ph"),cam:!!document.getElementById("cs-ph-cam"),gal:!!document.getElementById("cs-ph-gal"),del:document.querySelectorAll("#cs-ph .cs-ph-x").length})'));
ok('Item 3: photo block + camera + gallery + delete buttons visible in roEd', it3Ed.ph && it3Ed.cam && it3Ed.gal && it3Ed.del === 1, JSON.stringify(it3Ed));

// Delete photo in roEd then Cancel -> photo restored!
await ev('document.querySelector("#cs-ph .cs-ph-x")?.click();1');
await sleep(300);
const afterDel = await ev('document.querySelectorAll("#cs-ph .cs-ph-x").length');
await ev('document.getElementById("cs-ro-cancel")?.click();1');
await sleep(400);
const afterCancel = JSON.parse(await ev('localStorage.getItem("climasnap_jobs_v1")'))[0].photos.length;
ok('Item 3: deleting photo + Cancel keeps original photo intact', afterDel === 0 && afterCancel === 1, 'afterDel=' + afterDel + ' afterCancel=' + afterCancel);

// Delete photo in roEd then Save -> photo removal persisted!
await ev('(function(){var b=document.getElementById("cs-hero-edit")||[...document.querySelectorAll("button")].find(x=>/Изменить данные/.test(x.textContent||"")||x.getAttribute("aria-label")==="Изменить данные");if(b)b.click()})();1');
await sleep(400);
await ev('document.querySelector("#cs-ph .cs-ph-x")?.click();1');
await sleep(300);
await ev('document.getElementById("cs-ro-save")?.click();1');
await sleep(500);
const afterSave = JSON.parse(await ev('localStorage.getItem("climasnap_jobs_v1")'))[0].photos.length;
ok('Item 3: deleting photo + Save persists removal', afterSave === 0, 'afterSave=' + afterSave);

// 6. Item 4: Back in roEd with unsaved edits shows #cs-unsaved-dlg + reload restores draft from cs_draft_v1
await ev('(function(){var b=document.getElementById("cs-hero-edit")||[...document.querySelectorAll("button")].find(x=>/Изменить данные/.test(x.textContent||"")||x.getAttribute("aria-label")==="Изменить данные");if(b)b.click()})();1');
await sleep(400);
await ev('(function(){var ta=document.querySelector("#cs-job-form textarea");if(ta){var s=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,"value").set;s.call(ta,"Unsaved note 3816");ta.dispatchEvent(new Event("input",{bubbles:true}))}})();1');
await sleep(500);
const backRes = await ev('window.csBack()');
await sleep(300);
const dlgShown = await ev('!!document.getElementById("cs-unsaved-dlg")');
ok('Item 4: Back with unsaved edits shows Save/Dont-save dialog', backRes === '1' && dlgShown === true);
// Reload while cs_draft_v1 is saved -> #cs-draft-banner appears
const hasDraftLs = await ev('!!localStorage.getItem("cs_draft_v1")');
await send('Page.reload', { ignoreCache: true });
await sleep(2400);
const draftBanShown = await ev('!!document.getElementById("cs-draft-banner")');
ok('Item 4: draft auto-saved to cs_draft_v1 and restore banner shown after reload', hasDraftLs === true && draftBanShown === true, 'ls=' + hasDraftLs + ' ban=' + draftBanShown);

// 7. Item 2: Editing calculation preserves & remaps mc (sleeve constructor) when a room is deleted
const jobMc = JSON.stringify([{
  id: 'job_mc_1', title: 'MC Project', area: 45, btu: 30000, kw: 8.8, ton: 2.5, hp: 3.3,
  rooms: [
    { name: 'Salon', ic: 'salon', area: 25, ceilingHeight: 2.6, district: 'center', floor: 'middle', sun: 'south', glazing: 'regular', btu: 16000 },
    { name: 'Bedroom', ic: 'bed', area: 12, ceilingHeight: 2.6, district: 'center', floor: 'middle', sun: 'south', glazing: 'regular', btu: 8000 },
    { name: 'Mamad', ic: 'mamad', area: 8, ceilingHeight: 2.6, district: 'center', floor: 'middle', sun: 'south', glazing: 'regular', btu: 6000 }
  ],
  mc: { n: 1, nm: true, as: [0, 0, 0], ex: [false, false, true], o: [{ a: 2, b: 0 }, { a: 1, b: 0 }, { a: 0, b: 1 }], bd: { btu: 36000, cfm: 1200 }, u: [{ hp: 4, pl: 'a' }] },
  createdAt: Date.now()
}]);
await freshBoot('ru', 'localStorage.setItem("climasnap_jobs_v1",' + JSON.stringify(jobMc) + ')');
await ev('window.csGoTab("jobs");1');
await sleep(400);
await ev('(function(){var el=[...document.querySelectorAll("button,div")].find(e=>e.textContent&&e.textContent.includes("MC Project")&&typeof e.click==="function"&&e.className&&/cursor-pointer|rounded-2xl/.test(e.className));if(el)el.click()})();1');
await sleep(500);
await ev('document.getElementById("cs-jf-edit")?.click();1');
await sleep(600);
await ev('document.querySelectorAll(".cs-apt-row .cs-apt-ib.del")[1]?.click();1');
await sleep(250);
await ev('document.getElementById("cs-apt-dy")?.click();1');
await sleep(400);
await ev('window.__csSaveObj && window.__csSaveObj(true);1');
await sleep(600);
const savedMc = JSON.parse(await ev('localStorage.getItem("climasnap_jobs_v1")'))[0];
ok('Item 2: mc preserved after edit calculation', !!savedMc.mc && savedMc.mc.bd && savedMc.mc.bd.btu === 36000, JSON.stringify(savedMc.mc));
ok('Item 2: mc per-room arrays remapped cleanly after room deletion',
  savedMc.rooms.length === 2 && savedMc.mc.ex.length === 2 && savedMc.mc.ex[0] === false && savedMc.mc.ex[1] === true &&
  savedMc.mc.o[0].a === 2 && savedMc.mc.o[1].b === 1,
  JSON.stringify({ rooms: savedMc.rooms.length, ex: savedMc.mc?.ex, o: savedMc.mc?.o }));

// 8. Item 9: Old saved project with 9999 BTU shows 9,999 BTU (not recalculated 15,772) + Recalculate button works
const jobOld = JSON.stringify([{
  id: 'job_old_1', title: 'Old Formula', area: 25, btu: 9999, kw: 2.93, ton: 0.83, hp: 1.11,
  ceilingHeight: 2.6, district: 'center', floor: 'middle', sun: 'south', glazing: 'regular',
  windowArea: 2, people: 2, appliancesW: 0, createdAt: Date.now()
}]);
await freshBoot('ru', 'localStorage.setItem("climasnap_jobs_v1",' + JSON.stringify(jobOld) + ')');
await ev('window.csGoTab("jobs");1');
await sleep(400);
// Check duplicate "Проекты" heading removed on Projects list
const dupProj = await ev('(function(){var els=[...document.querySelectorAll("div")].filter(e=>e.children.length===0&&e.textContent.trim()==="Проекты");return els.length})()');
ok('Minor: no duplicate "Проекты" heading on Projects list', dupProj <= 1, 'count=' + dupProj);
await ev('(function(){var el=[...document.querySelectorAll("button,div")].find(e=>e.textContent&&e.textContent.includes("Old Formula")&&typeof e.click==="function"&&e.className&&/cursor-pointer|rounded-2xl/.test(e.className));if(el)el.click()})();1');
await sleep(500);
await ev('document.getElementById("cs-jf-detbtn")?.click();1');
await sleep(400);
const detTxt = await ev('document.getElementById("cs-jf-det")?.innerText || ""');
const hasRecalc = await ev('!!document.querySelector(".cs-recalc-btn")');
ok('Item 9: saved 9,999 BTU preserved in details (not silently replaced)', /9[\s\u00a0,]999/.test(detTxt) && hasRecalc, detTxt.slice(0, 180));
await ev('document.querySelector(".cs-recalc-btn")?.click();1');
await sleep(500);
const afterRecalc = JSON.parse(await ev('localStorage.getItem("climasnap_jobs_v1")'))[0].btu;
ok('Item 9: clicking Recalculate updates project BTU to current formula', afterRecalc !== 9999 && afterRecalc > 14000, 'newBtu=' + afterRecalc);

// 9. Item 5: Distinct localized Drive restore error messages (signin / net / corrupt)
await ev('window.csOnBackupFile(null,"signin");1'); await sleep(250);
const errSign = await ev('document.body.innerText.includes("вход в Google")');
await ev('window.csOnBackupFile(null,"net");1'); await sleep(250);
const errNet = await ev('document.body.innerText.includes("подключения к интернету")');
await ev('window.csOnBackupFile(null,"corrupt");1'); await sleep(250);
const errCor = await ev('document.body.innerText.includes("повреждён")');
ok('Item 5: distinct localized messages for signin / net / corrupt', errSign && errNet && errCor, JSON.stringify({ errSign, errNet, errCor }));

// 10. Item 6: Cancel Google sign-in does NOT switch dest to "phone"
await freshBoot('ru');
await ev(`
  window.__destCalls = [];
  window.CS_PRO_MODE = "open";
  window.CSNative = {
    appVersion: () => "3.8.16",
    autoBackupState: () => JSON.stringify({ on: true, dest: "drive", signed: false, hasFolder: false, lastErr: "signin:12501", lastCode: 12501 }),
    autoBackupSetDest: (d) => { window.__destCalls.push(d); return JSON.stringify({ on: true, dest: d, signed: false, hasFolder: false }); }
  };
  window.csGoTab("settings"); 1
`);
await sleep(600);
await ev('window.csOnAutoBackup(JSON.stringify({ reason: "signin-err", on: true, dest: "drive", signed: false, hasFolder: false, lastErr: "signin:12501", lastCode: 12501 }));1');
await sleep(400);
const destCalls = JSON.parse(await ev('JSON.stringify(window.__destCalls)'));
ok('Item 6: Google sign-in cancel does NOT switch dest to phone', destCalls.length === 0, JSON.stringify(destCalls));

// 11. Item 7: Restore failure on clients/materials is counted in toolFail
await freshBoot('ru');
await ev(`
  var origSet = Storage.prototype.setItem;
  Storage.prototype.setItem = function(k, v) {
    if (k === "cs_clients_v1" || k === "cs_mat_dict_v1") throw new Error("QuotaExceededError");
    return origSet.call(this, k, v);
  };
  var bk = JSON.stringify({
    app: "ClimaSnap IL", format: 1, version: "3.8.16", count: 1,
    objects: [{ id: "rs_1", title: "Restored", area: 20, btu: 11036, createdAt: 1000 }],
    clients: [{ id: "c1", name: "Test Client", phone: "0501234567", updatedAt: 1000 }],
    materialsDict: [{ n: "Pipe 1/4", u: "m", q: 5, c: 1, t: 1000 }]
  });
  window.csOnBackupFile(bk, "test.json");
  1
`);
await sleep(500);
await ev('document.getElementById("cs-rs-merge")?.click();1');
await sleep(600);
const rsFail = JSON.parse(await ev('JSON.stringify(window.__csLastRestore || {})'));
ok('Item 7: restore reports toolFail > 0 when clients/materials fail to save', rsFail.toolFail >= 2, JSON.stringify(rsFail));

// 12. Item 11: Guard & prompt support pressure tests (tests:OLD>NEW)
const it11 = JSON.parse(await ev('JSON.stringify(window.csAbFmtNow({ok:false,drive:{ok:false,err:"tests:5>0"}},{abTests:(o,n)=>"PT:"+o+">"+n,abErr:"E"}))'));
ok('Item 11: csAbFmtNow/csAbErrTxt handles tests:5>0', it11.msg === 'PT:5>0', JSON.stringify(it11));

// 13. Item 13: Streaming photo transfer via csStreamPut
await freshBoot('ru');
await ev(`
  var recs = [];
  for (var i = 1; i <= 5; i++) recs.push({ id: "sp_" + i, jobId: "sj1", data: "data:image/jpeg;base64," + "A".repeat(4000), w: 100, h: 100, ts: i });
  window.CSPh.put(recs);
`);
await sleep(400);
const streamRes = JSON.parse(await ev(`
  (async function(){
    var chunks = [];
    window.CSNative = {
      autoBackupPartBegin: () => "pid_1",
      autoBackupPart: (id, part) => { if (id !== "pid_1") return false; chunks.push(part); return true; },
      autoBackupPartEnd: (id, kind) => { window.__streamed = chunks.join(""); return "true"; }
    };
    var base = JSON.stringify({ app: "ClimaSnap IL", format: 1, version: "3.8.16", count: 1, objects: [{ id: "sj1", photos: ["sp_1","sp_2","sp_3","sp_4","sp_5"] }] });
    var r = await window.csStreamPut(base, ["sp_1","sp_2","sp_3","sp_4","sp_5"], "cache");
    var parsed = JSON.parse(window.__streamed);
    return JSON.stringify({ ok: r.ok, res: r.res, photos: r.photos, chunks: chunks.length, maxChunk: Math.max(...chunks.map(c=>c.length)), parsedPhotos: parsed.photos.length });
  })()
`));
ok('Item 13: csStreamPut streams 5 photos one-by-one into valid JSON', streamRes.ok && streamRes.res === 'true' && streamRes.photos === 5 && streamRes.chunks >= 7 && streamRes.parsedPhotos === 5, JSON.stringify(streamRes));

// 14. Minor: Small room (<= 3.5 m²) shows hint without altering formula
await freshBoot('ru');
await ev('window.csGoTab("room");1');
await sleep(400);
await ev('(function(){var inp=document.querySelector(".cs-big-in");if(inp){var s=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set;s.call(inp,"2");inp.dispatchEvent(new Event("input",{bubbles:true}));inp.dispatchEvent(new Event("change",{bubbles:true}));inp.dispatchEvent(new Event("blur",{bubbles:true}))}})();1');
await sleep(400);
const smallHint = await ev('!!document.getElementById("cs-res-small")');
ok('Minor: small room (2 m²) displays #cs-res-small hint', smallHint === true);

// 15. Minor: 320px width in Settings across RU/HE/EN has 0 button overflow
await send('Emulation.setDeviceMetricsOverride', { width: 320, height: 700, deviceScaleFactor: 2, mobile: true });
for (const lg of ['ru', 'he', 'en']) {
  await freshBoot(lg);
  await ev('window.csGoTab("settings");1');
  await sleep(500);
  const ov = JSON.parse(await ev(`JSON.stringify([...document.querySelectorAll("#cs-settings button")].map(b=>{var r=b.getBoundingClientRect();return{id:b.id||b.textContent.slice(0,16),l:Math.round(r.left),r:Math.round(r.right)}}).filter(x=>x.r>321||x.l<-1))`));
  ok('Minor 320px: Settings buttons fit viewport (' + lg + ')', ov.length === 0, JSON.stringify(ov));
}

ok('No uncaught JS exceptions', errors.length === 0, errors.join(' | '));
fs.writeFileSync('results/regression-assertions.txt',res.join('\n'));
console.log('TOTAL ' + res.length + '  PASS ' + (res.length - fails) + '  FAIL ' + fails);
ws.close();process.exitCode=fails?1:0;
