# AquaBalance UI test on the emulator. No sources here: it only drives the owner's debug APK.
# Capacitor/WebView app: buttons are found by their visible text (Russian UI after the language switch).
import subprocess,re,sys,time,os,traceback
import xml.etree.ElementTree as ET
API=int(sys.argv[1]); APK=sys.argv[2]; PKG='com.denisairtech.aquabalance'; OUT='results'; os.makedirs(OUT,exist_ok=True)
rep=open(f'{OUT}/report.txt','w')
def log(*a):
    s=' '.join(str(x) for x in a); print(s,flush=True); rep.write(s+'\n'); rep.flush()
def adb(*a,t=90,b=False):
    try: r=subprocess.run(['adb',*a],capture_output=True,timeout=t)
    except subprocess.TimeoutExpired: return b'' if b else 'TIMEOUT'
    return r.stdout if b else (r.stdout+r.stderr).decode('utf8','replace')
sh=lambda c,t=90: adb('shell',c,t=t)
n=[0]
def shot(name):
    n[0]+=1; d=adb('exec-out','screencap','-p',b=True); open(f'{OUT}/{n[0]:02d}-{name}.png','wb').write(d)
def ui_nodes():
    for _ in range(2):
        sh('rm -f /sdcard/u.xml'); r=sh('timeout 15 uiautomator dump /sdcard/u.xml',t=30); x=adb('exec-out','cat','/sdcard/u.xml',b=True).decode('utf8','replace')
        try: root=ET.fromstring(x)
        except Exception: time.sleep(1); continue
        o=[]
        for e in root.iter('node'):
            b=list(map(int,re.findall(r'-?\d+',e.get('bounds','')))) or [0]*4
            o.append(dict(t=e.get('text') or '',d=e.get('content-desc') or '',c=(e.get('class') or '').split('.')[-1],p=e.get('package'),id=(e.get('resource-id') or '').split(':id/')[-1],b=b,ck=e.get('checked')))
            if o[-1]['c']=='WebView' and o[-1]['p']==PKG: WV['b']=b
        return o
    return []
# --- WebView DOM through Chrome DevTools (debug APK only). Taps still go through adb input tap. ---
WV={'pid':None,'ws':None,'b':None,'id':0}
JS=r"""(()=>{const dpr=devicePixelRatio,W=innerWidth,H=innerHeight,o=[];
for(const el of document.querySelectorAll('body *')){const tag=el.tagName;if(tag==='SCRIPT'||tag==='STYLE'||el.closest('svg'))continue;
const r=el.getBoundingClientRect();const x0=Math.max(0,r.left),y0=Math.max(0,r.top),x1=Math.min(W,r.right),y1=Math.min(H,r.bottom);if(x1-x0<2||y1-y0<2)continue;
const cs=getComputedStyle(el);if(cs.visibility==='hidden'||+cs.opacity===0)continue;
const role=el.getAttribute('role')||'';const own=[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
const ctl=tag==='BUTTON'||tag==='INPUT'||tag==='TEXTAREA'||tag==='SELECT'||tag==='A'||role==='switch'||role==='radio';
const al=el.getAttribute('aria-label')||'';if(!own&&!ctl&&!al)continue;
const h=document.elementFromPoint((x0+x1)/2,(y0+y1)/2);if(h&&!(h===el||el.contains(h)||h.contains(el)))continue;
let t=(tag==='INPUT'||tag==='TEXTAREA')?(el.value||''):(el.innerText||'').trim().replace(/\s+/g,' ');if(t.length>240)t=t.slice(0,240);
const c=(tag==='INPUT'&&el.type==='checkbox')?'CheckBox':role==='switch'?'Switch':(tag==='INPUT'||tag==='TEXTAREA')?'EditText':tag==='BUTTON'?'Button':'View';
const ck=c==='CheckBox'?String(el.checked):c==='Switch'?String(el.getAttribute('aria-checked')):null;
o.push({t,d:al||el.getAttribute('placeholder')||'',c,ck,id:(el.dataset&&el.dataset.testid)||el.id||'',b:[x0,y0,x1,y1].map(v=>Math.round(v*dpr))});}
return JSON.stringify({o,dpr,W,H,sy:scrollY,dir:document.documentElement.dir,lang:document.documentElement.lang});})()"""
def cdp_connect():
    pid=sh(f'pidof {PKG}').strip().split(' ')[0]
    if not pid: return False
    if WV['pid']==pid and WV['ws']: return True
    try:
        import websocket,json,urllib.request
        adb('forward','--remove-all'); adb('forward','tcp:9222',f'localabstract:webview_devtools_remote_{pid}')
        for _ in range(10):
            try:
                tl=json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list',timeout=5)); tl=[x for x in tl if x.get('type')=='page']
                if tl: break
            except Exception: pass
            time.sleep(1)
        WV['ws']=websocket.create_connection(tl[0]['webSocketDebuggerUrl'],timeout=20,suppress_origin=True); WV['pid']=pid; return True
    except Exception as e:
        log('cdp connect failed:',repr(e)[:200]); WV['ws']=None; return False
def js(expr):
    import json
    for _ in range(2):
        if not cdp_connect(): return None
        try:
            WV['id']+=1; i=WV['id']; WV['ws'].send(json.dumps({'id':i,'method':'Runtime.evaluate','params':{'expression':expr,'returnByValue':True}}))
            while True:
                m=json.loads(WV['ws'].recv())
                if m.get('id')==i: return m.get('result',{}).get('result',{}).get('value')
        except Exception as e:
            log('cdp error:',repr(e)[:120]); WV['ws']=None; WV['pid']=None
    return None
def web_offset():
    if WV['b']: return WV['b'][0],WV['b'][1]
    m=re.search(r'type=statusBars[^\n]*?frame=\[0,0\]\[\d+,(\d+)\]',sh('dumpsys window'))
    return 0,(int(m[1]) if m else 0)
def web_nodes():
    import json
    v=js(JS)
    if not v: return None
    d=json.loads(v); ox,oy=web_offset(); WV['last']=d
    for x in d['o']: x['b']=[x['b'][0]+ox,x['b'][1]+oy,x['b'][2]+ox,x['b'][3]+oy]; x['p']=PKG
    return d['o']
def focus(): return ''.join(l for l in sh('dumpsys window').splitlines() if 'mCurrentFocus' in l)
def nodes():
    if f'{PKG}/' in focus():
        w=web_nodes()
        if w is not None: return w
    return ui_nodes()
def texts(): return [x['t'] or x['d'] for x in nodes() if (x['t'] or x['d'])]
def dump(name):
    with open(f'{OUT}/{name}.txt','w') as f:
        for x in nodes():
            if x['t'] or x['d'] or x['id'] or x['c'] in ('CheckBox','EditText','Switch'): f.write(f"{x['c']} id={x['id']} b={x['b']} t={x['t']!r} d={x['d']!r} checked={x['ck']}\n")
def find(pat,cls=None):
    r=[x for x in nodes() if x['b'][2]>x['b'][0] and x['b'][3]>x['b'][1] and x['b'][1]>=0 and (cls is None or x['c']==cls) and (pat is None or re.search(pat,x['t']) or re.search(pat,x['d']))]
    return r[::-1]
def tapxy(b): sh(f'input tap {(b[0]+b[2])//2} {(b[1]+b[3])//2}'); time.sleep(1.3)
def tap(pat,wait=12,must=True,cls=None):
    e=time.time()+wait
    while time.time()<e:
        r=find(pat,cls=cls)
        if r: tapxy(r[0]['b']); return True
        time.sleep(1)
    if must: raise AssertionError(f'not found: {pat}')
    return False
def has(pat,wait=6):
    e=time.time()+wait
    while time.time()<e:
        if find(pat): return True
        time.sleep(1)
    return False
def stap(pat,tries=8,must=True):
    """tap, scrolling down (then up) until the text shows"""
    for _ in range(tries):
        if tap(pat,wait=2,must=False): return True
        sh('input swipe 540 1700 540 900 350'); time.sleep(1)
    for _ in range(tries):
        if tap(pat,wait=1,must=False): return True
        sh('input swipe 540 900 540 1700 350'); time.sleep(1)
    if must: raise AssertionError(f'not found (scrolled): {pat}')
    return False
def shas(pat,tries=8):
    for _ in range(tries):
        if has(pat,2): return True
        sh('input swipe 540 1700 540 900 350'); time.sleep(1)
    return False
def top():
    if js('window.scrollTo(0,0);document.querySelectorAll("*").forEach(e=>{if(e.scrollTop)e.scrollTop=0});1') is None:
        for _ in range(6): sh('input swipe 540 600 540 1900 200')
    time.sleep(1)
def hidekb():
    if 'mInputShown=true' in sh('dumpsys input_method'): sh('input keyevent 4'); time.sleep(1.5)
def alive(): return bool(sh(f'pidof {PKG}').strip())
def front(): return PKG in ''.join(l for l in sh('dumpsys activity activities').splitlines() if 'ResumedActivity' in l)
def calm():
    if find('responding'): tap('^(Wait|Подождать)$',wait=2,must=False)
def allow():
    return tap(r'^(Allow|ALLOW|While using the app|Разрешить)$',wait=4,must=False)
def start():
    r=sh(f'am start -W -n {PKG}/.MainActivity'); time.sleep(6); return re.findall(r'(LaunchState|TotalTime|Status): (\S+)',r)
def restart(): sh(f'am force-stop {PKG}'); return start()
MENU='^(Меню|Menu|תפריט)$'
def menubtn(): return find(MENU,cls='Button')
def drawer_open(): return bool(find(MENU,cls='View'))   # <nav aria-label="Меню">
def reset():
    """close drawer/sheets/pages/paywall until the header menu button shows; restart if it never does"""
    for _ in range(5):
        if menubtn() and not drawer_open(): return
        if not drawer_open():
            top()
            if menubtn(): return
        sh('input keyevent 4'); time.sleep(1.5)
        if not front(): start()
    log('reset: restart'); restart()
def menu():
    reset(); b=menubtn()
    if not b: raise AssertionError('menu button not found')
    tapxy(b[0]['b']); time.sleep(1)
    if not drawer_open(): raise AssertionError('drawer did not open')
def go(tab):  # drawer navigation: Главная / Стакан / История / Профиль
    menu(); tap(tab+'$'); time.sleep(1.5)
def drunk():
    """value shown under ВЫПИТО on the home screen (the big number); -1 when not found"""
    m=[x['t'] for x in nodes() if re.fullmatch(r'\d{1,5}\s?/\s?\d{3,5}\s?мл',x['t'] or '')]
    if m: return int(re.match(r'\d+',m[0])[0])
    return -1
def alarms():
    now=int(sh('date +%s').strip()); o=[]
    for l in sh('dumpsys alarm').splitlines():
        if 'Alarm{' in l and PKG in l:
            m=re.search(r'(?:origWhen|when) (\d{13})',l)
            if m and now-60<int(m[1])/1000<now+30*86400: o.append(int(m[1])//60000)
    return [time.strftime('%d.%m %H:%M',time.gmtime(x*60)) for x in sorted(set(o))]
def notifs():
    nt=[l.strip() for l in sh('dumpsys notification --noredact').splitlines()]
    k=[i for i,l in enumerate(nt) if 'NotificationRecord' in l and PKG in l]
    return [[l for l in nt[i:i+90] if re.match(r'android\.(title|text)=',l)][:2] for i in k]
res=[]
def step(name):
    def deco(f):
        log('\n###',name); calm()
        try: r=f(); res.append((name,'OK' if r is not False else 'FAIL',''))
        except Exception as e: res.append((name,'FAIL',str(e)[:200])); log(traceback.format_exc()[-700:])
        shot(re.sub(r'\W+','_',name))
        if res[-1][1]=='FAIL': dump(f'{n[0]:02d}-dump')
        log('   ->',res[-1][1]); return f
    return deco
adb('logcat','-c'); sh('settings put system screen_off_timeout 1800000'); sh('settings put secure show_ime_with_hard_keyboard 1'); sh('settings put global hide_error_dialogs 1')
log('API',API,sh('getprop ro.build.version.release').strip(),'locale',sh('getprop persist.sys.locale').strip(),'webview',re.findall(r'Current WebView package.*',sh('dumpsys webviewupdate')))

@step('install')
def _():
    r=adb('install','-r',APK,t=180); log(r.strip()); v=re.findall(r'versionName=\S+|versionCode=\d+',sh(f'dumpsys package {PKG}')); log(v); return 'Success' in r and 'versionName=1.4.0' in v
@step('first launch: consent screen, no permission dialog yet')
def _():
    log(start()); time.sleep(3); u=ui_nodes(); log('uiautomator nodes',len(u),'webview bounds',WV['b']); dump('launch'); t=texts(); log('first texts:',t[:25]); log('cdp ok:',WV['ws'] is not None)
    dlg=bool(find(r'^(Allow|Разрешить)$')); log('permission dialog before consent:',dlg)
    return alive() and front() and not dlg and has(r'English',3) and has(r'Русский',3)
@step('consent: switch to Russian')
def _():
    tap('^Русский$'); time.sleep(2); return has('Продолжить',4) or shas('Продолжить')
@step('consent: Continue without ticks is blocked')
def _():
    stap('^Продолжить$'); time.sleep(2); hint=has('Отметьте',4); log('hint shown:',hint, [x for x in texts() if 'Отметьте' in x][:2])
    return hint and bool(find(None,cls='CheckBox'))
@step('consent: tick 3 boxes, notifications on, continue')
def _():
    top(); done=0
    for _ in range(8):
        for c in find(None,cls='CheckBox')[::-1]:
            if c['ck']=='false': tapxy(c['b']); done+=1
        if len([c for c in find(None,cls='CheckBox') if c['ck']=='true'])>=3: break
        sh('input swipe 540 1600 540 1000 350'); time.sleep(1)
    ck=[c['ck'] for c in find(None,cls='CheckBox')]; log('checkboxes after ticking:',ck,'taps',done)
    shas('Продолжить'); sw=find(None,cls='Switch'); log('switches:',[(x['d'][:40],x['ck']) for x in sw])
    if sw: tapxy(sw[0]['b']); time.sleep(3); log('notification permission dialog:',allow()); time.sleep(2); log('switch after:',[x['ck'] for x in find(None,cls='Switch')])
    else: log('no Switch node found for notifications')
    shot('consent_filled'); stap('^Продолжить$'); time.sleep(3)
    log('notification permission:',re.findall(r'POST_NOTIFICATIONS: granted=\w+',sh(f'dumpsys package {PKG}')))
    return not has('^Продолжить$',2) or has('Начать',3)
@step('welcome: Start')
def _():
    log(texts()[:20]); tap('Начать'); return has('Ваши данные',8)
@step('profile step 1: name, weight 80')
def _():
    e=[x for x in find(None,cls='EditText')][::-1]; log('fields:',[(x['t'],x['b']) for x in e])
    tapxy(e[0]['b']); sh("input text 'Denis'"); time.sleep(.8); hidekb()
    w=[x for x in find(None,cls='EditText')[::-1]]
    if len(w)>=4:
        tapxy(w[3]['b']); sh('input keyevent 67'); sh('input keyevent 67'); sh('input keyevent 67'); sh('input text 80'); time.sleep(.8); hidekb()
    shot('step1_filled'); stap('^Продолжить$'); return has('Образ жизни',8)
@step('profile step 2: activity, calculate')
def _():
    tap('^Средняя'); time.sleep(1); stap('Рассчитать цель'); time.sleep(3); t=texts(); log('result texts:',t[:40])
    return has('ЦЕЛЬ',6)
@step('result: go to tracker')
def _():
    stap('К трекеру'); time.sleep(3); log('permission dialog:',allow()); return has('Привет',8) and has('Denis',3)
@step('home: menu button stays visible when scrolled')
def _():
    top(); a=bool(menubtn()); sh('input swipe 540 1700 540 700 400'); time.sleep(1.5); b=bool(menubtn()); sy=(WV.get('last') or {}).get('sy'); shot('home_scrolled')
    log('menu visible at top:',a,'after scroll:',b,'scrollY',sy)
    st=js("JSON.stringify({html:getComputedStyle(document.documentElement).overflowX,body:getComputedStyle(document.body).overflowX})"); log('overflow-x html/body:',st)
    js("document.documentElement.style.overflowX='clip';document.body.style.overflowX='clip';1"); top(); sh('input swipe 540 1700 540 700 400'); time.sleep(1.5); c2=bool(menubtn()); log('probe: with overflow-x:clip instead of hidden, menu visible after scroll:',c2); shot('probe_clip')
    restart(); top()
    go('Профиль'); sh('input swipe 540 1700 540 700 400'); time.sleep(1.5); c=bool(menubtn()); shot('profile_scrolled'); log('profile tab: menu visible after scroll:',c); go('Главная'); top(); return a and b
@step('drink 250 and +100')
def _():
    top(); d0=drunk(); tap(r'^💧\s*Выпить'); time.sleep(2); d1=drunk(); tap('100\\s?мл$'); time.sleep(2); d2=drunk(); log('drunk:',d0,d1,d2); return d0==0 and d1==250 and d2==350
@step('undo last entry')
def _():
    tap('Отменить последнюю запись'); time.sleep(2); d=drunk(); log('after undo:',d); return d==250
@step('large intake warning')
def _():
    for _ in range(4): tap(r'^💧\s*Выпить',wait=4); time.sleep(1.2)
    d=drunk(); w=has('много воды',5); log('drunk',d,'warning',w,[x for x in texts() if 'много' in x][:1]); return d==1250 and w
@step('glass tab: custom size 275')
def _():
    go('Стакан'); log(texts()[:40]); shot('glass_tab')
    e=find(None,cls='EditText')
    if not e: stap('СВОЙ ОБЪ',must=False); e=find(None,cls='EditText')
    e=[x for x in e if 'Например' in x['d']] or e; tapxy(e[0]['b']); sh('input text 275'); time.sleep(1); hidekb(); tap('^OK$',wait=3); time.sleep(1); shot('glass_275')
    go('Главная'); top(); ok=has(r'275\s?мл',5); log('home shows 275:',ok); return ok
@step('history tab')
def _():
    go('История'); time.sleep(2); t=texts(); log(t[:40]); return has('История 7 дней',5) or has('ВСЕ ЗАПИСИ',3)
@step('profile tab')
def _():
    go('Профиль'); time.sleep(2); log(texts()[:40]); return shas('80 кг') and has('Denis',2)
@step('paywall without Play')
def _():
    menu(); stap('AquaBalance PRO|PRO'); time.sleep(3); shot('paywall'); dump('paywall'); log(texts()[:40])
    tap(r'(Купить|Оформить|Навсегда|Продолжить)',wait=4,must=False); time.sleep(4); shot('buy'); dump('buy'); r=alive(); log('alive after buy tap:',r)
    for _ in range(3):
        if has('Привет',1) or has('^Меню$',1): break
        sh('input keyevent 4'); time.sleep(1.5)
    return r
@step('quick settings tile (free -> paywall)')
def _():
    r=sh(f'cmd statusbar add-tile {PKG}/.WaterTile'); log('add-tile',r.strip()); time.sleep(2); sh('cmd statusbar expand-settings'); time.sleep(3); shot('qs_free')
    r=sh(f'cmd statusbar click-tile {PKG}/.WaterTile'); log('click-tile',r.strip()); time.sleep(4); log(texts()[:20]); ok=front() and alive(); sh('cmd statusbar collapse')
    for _ in range(3):
        if has('Привет',1): break
        sh('input keyevent 4'); time.sleep(1.5)
    return ok
@step('debug PRO switch')
def _():
    go('Профиль'); stap('DEBUG: включить тестовый PRO'); time.sleep(3); log(texts()[:30]); return shas('PRO активен|DEBUG: выключить|разблокирован')
@step('quick settings tile (PRO -> +glass)')
def _():
    go('Главная'); d0=drunk(); sh(f'cmd statusbar click-tile {PKG}/.WaterTile'); time.sleep(3); sh('cmd statusbar collapse'); time.sleep(2)
    d1=drunk(); log('app open, after tile:',d0,'->',d1)
    sh('input keyevent 3'); time.sleep(3); sh(f'cmd statusbar click-tile {PKG}/.WaterTile'); time.sleep(3); sh('cmd statusbar collapse')
    sh(f'am start -n {PKG}/.MainActivity'); time.sleep(4); d2=[drunk()]
    for _ in range(4): time.sleep(4); d2.append(drunk())
    log('app in background, tile, resume:',d2)
    sh(f'am force-stop {PKG}'); time.sleep(1); sh(f'cmd statusbar click-tile {PKG}/.WaterTile'); time.sleep(3); sh('cmd statusbar collapse')
    start(); d3=[drunk()]
    for _ in range(4): time.sleep(4); d3.append(drunk())
    log('app closed, tile, cold start:',d3)
    sh('input keyevent 3'); time.sleep(2); sh(f'am start -n {PKG}/.MainActivity'); time.sleep(5); d4=drunk(); log('after one more resume:',d4)
    g=d0 and d1-d0 if False else None
    return d1>d0 and d2[-1]>d1 and d3[-1]>d2[-1]
@step('sheets: notifications + test reminder')
def _():
    menu(); stap('Уведомления$'); time.sleep(2); log(texts()[:40]); shot('sheet_notif')
    t=stap('Тестовое уведомление|Тест напоминания',must=False); time.sleep(4); allow(); nf=notifs(); log('notifications:',nf)
    sh('input keyevent 4'); time.sleep(1); return bool(nf) or not t
@step('sheets: special situations (doctor mode warning)')
def _():
    menu(); stap('Особые ситуации$'); time.sleep(2); shot('sheet_modes'); stap('^Ввести значение$|^Изменить$',must=False); time.sleep(2); shot('mode_warning'); w=has('^Отмена$',3) and has('Понятно|Понял',2); log('warning screen:',w)
    tap('^Отмена$',wait=3,must=False); sh('input keyevent 4'); time.sleep(1); return alive()
@step('sheets: diary and PDF (PRO)')
def _():
    menu(); stap('Дневник и синхронизация$'); time.sleep(2); shot('sheet_sync'); log(texts()[:40])
    p=stap('PDF',must=False); time.sleep(6); shot('pdf'); log('pdf tap',p,'front',front(),texts()[:12]); r=alive()
    for _ in range(3):
        if front() and has('Привет',1): break
        sh('input keyevent 4'); time.sleep(1.5)
    return r
@step('pages: awards, weekly, containers, legal')
def _():
    ok=True
    for p in ['Достижения','Итоги недели','Мои ёмкости','Политика конфиденциальности']:
        menu(); f=stap(p+'$',must=False); time.sleep(2); shot('page_'+str(['Достижения','Итоги недели','Мои ёмкости','Политика конфиденциальности'].index(p))); log(p,f,front())
        ok=ok and f and alive()
        sh('input keyevent 4'); time.sleep(1.5)
        if not front(): start()
    return ok
@step('reminders scheduled')
def _():
    a=alarms(); log('ALARMS',a); return bool(a)
@step('reminder fires (clock jump)')
def _():
    sh('cmd notification cancel_all' if False else 'true'); log(adb('root').strip()); time.sleep(5); adb('wait-for-device'); sh('settings put global auto_time 0'); before=len(notifs()); log('before',sh('date').strip(),'notifs',before)
    for i in range(16):
        now=int(sh('date +%s').strip()); sh(f'date @{now+1800}'); n2=int(sh('date +%s').strip())
        if n2<now+1200: sh(f'cmd alarm set-time {(now+1800)*1000}'); n2=int(sh('date +%s').strip())
        sh('am broadcast -a android.intent.action.TIME_SET'); time.sleep(4); nf=notifs(); log(f'  step {i}: {time.strftime("%H:%M",time.gmtime(n2))} UTC',nf[:2])
        if len(nf)>before: sh('cmd statusbar expand-notifications'); time.sleep(2); shot('reminder_shade'); sh('cmd statusbar collapse'); return True
    return False
@step('restart keeps data')
def _():
    log(restart()); top(); d=drunk(); log('drunk after restart',d); return d>=1250 and has('Denis',3)
@step('Hebrew RTL')
def _():
    menu(); stap('^עברית$'); time.sleep(3); sh('input keyevent 4'); time.sleep(1); top(); shot('he_home'); t=texts(); log(t[:25])
    heb=sum(1 for x in t if re.search('[\u0590-\u05FF]',x)); m=menubtn(); d=(WV.get('last') or {}).get('dir'); log('hebrew strings',heb,'dir',d,'menu button',m[0]['b'] if m else None)
    menu(); time.sleep(1); shot('he_drawer'); stap('^Русский$'); time.sleep(2); sh('input keyevent 4'); time.sleep(1); return heb>=5 and d=='rtl' and has('Привет',4)
@step('dark theme')
def _():
    sh('cmd uimode night yes'); time.sleep(3); restart(); shot('dark'); sh('cmd uimode night no'); time.sleep(2); return alive()
@step('large font 1.3')
def _():
    sh('settings put system font_scale 1.3'); restart(); top(); shot('font_home'); go('Профиль'); time.sleep(1); shot('font_profile'); sh('settings put system font_scale 1.0'); return alive() and front()
@step('rotation')
def _():
    sh('settings put system accelerometer_rotation 0'); sh('settings put system user_rotation 1'); time.sleep(3); shot('land'); r=alive() and front(); sh('settings put system user_rotation 0'); time.sleep(2); return r and has('Привет|Профиль',3)
@step('back: tab -> menu -> home -> exit')
def _():
    restart(); go('История'); sh('input keyevent 4'); time.sleep(2); dr=drawer_open(); log('back from tab opened via menu -> menu shown again:',dr)
    if dr: sh('input keyevent 4'); time.sleep(2)
    top(); home=has('Привет',3) and not drawer_open(); log('second back -> home:',home)
    sh('input keyevent 4'); time.sleep(.8); toast=f'{PKG}/' in focus(); sh('input keyevent 4'); time.sleep(.4); sh('input keyevent 4'); time.sleep(2.5); out=f'{PKG}/' not in focus(); log('after 1st back on home still in app:',toast,'after quick 2nd back out:',out)
    start(); return dr and home and toast and out and has('Привет',5)
@step('monkey 3000')
def _():
    r=sh(f'monkey -v -p {PKG} --pct-syskeys 0 --pct-appswitch 0 --throttle 60 -s 7 --ignore-security-exceptions 3000',t=480); log(r[-600:]); return 'Events injected' in r and 'CRASH' not in r and 'ANR' not in r
lc=adb('logcat','-d','-v','time',t=60); open(f'{OUT}/logcat.txt','w').write(lc[-6000000:])
log('\n### crashes'); L=lc.splitlines()
for i,l in enumerate(L):
    if ('FATAL EXCEPTION' in l or 'ANR in' in l):
        blk='\n'.join(L[i:i+18])
        if PKG in blk: log(blk)
log('### js console')
for l in sorted({re.sub(r'^.*?chromium.*?: ','',l)[:300] for l in L if 'CONSOLE' in l and ('rror' in l or 'arn' in l)}): log(l)
log('\n### SUMMARY'); [log(f'{b:5}{a} {c}') for a,b,c in res]
with open(f'{OUT}/report.md','w') as f:
    ok=sum(1 for _,b,_ in res if b=='OK'); f.write(f'# AquaBalance emulator report\n\nAndroid {API}, Pixel 6, x86_64. Passed {ok} of {len(res)}.\n\n| # | Step | Result | Note |\n|---|---|---|---|\n')
    for i,(a,b,c) in enumerate(res,1): f.write(f'| {i} | {a} | {b} | {c.replace("|","/")} |\n')
