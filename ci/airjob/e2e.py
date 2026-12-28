import subprocess,re,sys,time,os,html,traceback
import xml.etree.ElementTree as ET
API=int(sys.argv[1]); APK=sys.argv[2]; PKG='com.denisairtech.airmaster'; OUT='results'; os.makedirs(OUT,exist_ok=True)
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
def nodes():
    for _ in range(4):
        sh('rm -f /sdcard/u.xml'); sh('uiautomator dump /sdcard/u.xml'); x=adb('exec-out','cat','/sdcard/u.xml',b=True).decode('utf8','replace')
        try: root=ET.fromstring(x)
        except Exception: time.sleep(1); continue
        o=[]
        for e in root.iter('node'):
            b=list(map(int,re.findall(r'-?\d+',e.get('bounds','')))) or [0]*4
            o.append(dict(t=e.get('text') or '',d=e.get('content-desc') or '',h=e.get('hint') or '',c=e.get('class').split('.')[-1],p=e.get('package'),id=e.get('resource-id') or '',b=b))
        return o
    return []
def dump(name):
    with open(f'{OUT}/{name}.txt','w') as f:
        for x in nodes():
            if x['t'] or x['d'] or x['id'] or x['c']=='EditText': f.write(f"{x['c']} id={x['id']} b={x['b']} t={x['t']!r} d={x['d']!r}\n")
def find(pat,cls=None,id=None):
    r=[x for x in nodes() if x['b'][2]>x['b'][0] and x['b'][3]>x['b'][1] and (id is None or x['id']==id) and (cls is None or x['c']==cls) and (pat is None or re.search(pat,x['t']) or re.search(pat,x['d']))]
    return r[::-1]
def tapxy(b): sh(f'input tap {(b[0]+b[2])//2} {(b[1]+b[3])//2}'); time.sleep(1.2)
def tap(pat=None,id=None,wait=12,must=True):
    e=time.time()+wait
    while time.time()<e:
        r=find(pat,id=id)
        if r: tapxy(r[0]['b']); return True
        time.sleep(1)
    if must: raise AssertionError(f'not found: {pat or id}')
    return False
def has(pat,wait=6):
    e=time.time()+wait
    while time.time()<e:
        if find(pat): return True
        time.sleep(1)
    return False
def typ(id,text):
    tap(id=id); sh("input text '"+text.replace(' ','%s')+"'"); time.sleep(.6)
def hidekb():
    if 'mInputShown=true' in sh('dumpsys input_method'): sh('input keyevent 4'); time.sleep(1.5)
def tapto(pat,goal,id=None,tries=4):
    for i in range(tries):
        tap(pat,id=id); time.sleep(1)
        if goal(): log(f'tap {pat or id}: worked on try {i+1}'); return True
        hidekb()
    raise AssertionError(f'{pat or id}: no effect after {tries} taps')
def alive(): return bool(sh(f'pidof {PKG}').strip())
def front(): return PKG in ''.join(l for l in sh('dumpsys activity activities').splitlines() if 'ResumedActivity' in l)
def calm():
    if find('responding'): tap('^Wait$',wait=2,must=False)
def allow():
    return tap(r'^(Allow|ALLOW|While using the app|Разрешить)$',wait=3,must=False)
def start():
    r=sh(f'am start -W -n {PKG}/.MainActivity'); time.sleep(5); return re.findall(r'(LaunchState|TotalTime|Status): (\S+)',r)
def alarms():
    now=int(sh('date +%s').strip()); o=[]
    for l in sh('dumpsys alarm').splitlines():
        if 'Alarm{' in l and PKG in l:
            m=re.search(r'(?:origWhen|when) (\d{13})',l)
            if m and now-60<int(m[1])/1000<now+30*86400: o.append(time.strftime('%d.%m %H:%M',time.gmtime(int(m[1])/1000))+' UTC '+l.strip()[:60])
    return sorted(set(o))
res=[]
def step(name):
    def deco(f):
        log('\n###',name); calm()
        try: r=f(); res.append((name,'OK' if r is not False else 'FAIL',''))
        except Exception as e: res.append((name,'FAIL',str(e)[:200])); log(traceback.format_exc()[-700:])
        shot(re.sub(r'\W+','_',name)); 
        if res[-1][1]=='FAIL': dump(f'{n[0]:02d}-dump')
        log('   ->',res[-1][1]); return f
    return deco
adb('logcat','-c'); sh('settings put system screen_off_timeout 1800000'); sh('settings put secure show_ime_with_hard_keyboard 1'); sh('settings put global hide_error_dialogs 1')
log('API',API,sh('getprop ro.build.version.release').strip(),'webview',re.findall(r'Current WebView package.*',sh('dumpsys webviewupdate')))

OLD='apk/AirJob-0.6.31.apk'
if False:  # no older build with the same debug key here
    @step('upgrade from 0.6.31 keeps data')
    def _():
        log(adb('install','-r',OLD,t=180).strip()); start(); tap('^Русский$'); tapto('^Далее',lambda:find(None,id='obBiz')); typ('obBiz','Denis Air Tech'); hidekb(); tapto('^Далее',lambda:find('^Готово')); tapto('^Готово',lambda:not find('^Готово$'))
        tap('^Клиенты$'); tap('Новый клиент'); typ('cfName','Old Client'); hidekb(); tapto(None,lambda:not find(None,id='cfSave'),id='cfSave'); time.sleep(2)
        r=adb('install','-r',APK,t=180); log('upgrade:',r.strip()); log(re.findall('versionName=\\S+',sh(f'dumpsys package {PKG}'))); start(); tap('^Клиенты$'); return 'Success' in r and has('Old Client')
    sh(f'pm clear {PKG}')
@step('install')
def _():
    r=adb('install','-g' if False else '-r',APK,t=180); log(r.strip()); return 'Success' in r
@step('first launch')
def _():
    log(start()); a=allow(); log('permission dialog on launch:',a); dump('launch'); return alive() and front()
@step('onboarding')
def _():
    tap('^Русский$'); tapto('^Далее',lambda:find(None,id='obBiz')); typ('obBiz','Denis Air Tech'); typ('obPhone','0501234567'); hidekb(); tapto('^Далее',lambda:find('^Готово')); tapto('^Готово',lambda:not find('^Готово$')); log('permission dialog:',allow()); shot('after_onboarding'); return has('Клиенты')
@step('bug address lost')
def _():
    tap('^Клиенты$'); tap('Новый клиент'); tap(id='cfSave'); time.sleep(3)
    typ('cfName','Bug Client'); hidekb()
    e=[x for x in nodes() if x['c']=='EditText']; log([ (x['id'],x['t'],x['h'],x['b']) for x in e])
    c=[x for x in e if 'Город' in x['t']+x['h']] or e[3:4]; tapxy(c[0]['b']); sh('input text Haifa'); hidekb(); shot('bug_filled')
    tapto(None,lambda:not find(None,id='cfSave'),id='cfSave'); tap('Bug Client'); time.sleep(1); f=has('Haifa',4); log('address kept after empty save:',f); shot('bug_result'); sh('input keyevent 4'); time.sleep(1); return f
@step('new client')
def _():
    tap('^Клиенты$'); tap('Новый клиент'); typ('cfName','Test Client'); typ('cfPhone','0521112233'); hidekb()
    e=[x for x in nodes() if x['c']=='EditText']; c=[x for x in e if 'Город' in x['t']+x['h']] or e[3:4]; tapxy(c[0]['b']); sh('input text Haifa'); hidekb()
    tapto(None,lambda:not find(None,id='cfSave'),id='cfSave'); tap('Test Client'); return has('Haifa')
@step('native date picker')
def _():
    tap('Новый выезд'); time.sleep(1); allow(); tap(id='jDate'); time.sleep(2); shot('date_picker'); dump('date_picker'); sh('input keyevent 4'); time.sleep(1); return has('Время')
@step('new job with reminder')
def _():
    for _ in range(6): tap(id='jStartPlus')
    shot('job_form'); tap(id='jSave'); time.sleep(2)
    if find('Всё равно'): shot('job_confirm'); tap('Всё равно')
    log('dialog allow:',allow()); time.sleep(2); shot('job_saved'); dump('job_saved'); a=alarms(); log('ALARMS',a); return bool(a)
@step('restart keeps data')
def _():
    sh(f'am force-stop {PKG}'); log(start()); tap('^Клиенты$'); return has('Test Client') and has('Bug Client')
@step('reboot keeps alarm')
def _():
    adb('reboot'); adb('wait-for-device',t=240)
    for _ in range(90):
        if sh('getprop sys.boot_completed').strip()=='1': break
        time.sleep(2)
    time.sleep(25); sh('input keyevent 82'); a=alarms(); log('ALARMS after boot',a)
    if not a: time.sleep(60); a=alarms(); log('ALARMS +60s',a)
    return bool(a)
@step('reminder fires')
def _():
    log(adb('root').strip()); time.sleep(5); adb('wait-for-device'); sh('settings put global auto_time 0'); sh('settings put global auto_time_zone 0'); log('before',sh('date').strip())
    for i in range(14):
        now=int(sh('date +%s').strip()); r=sh(f'date @{now+900}').strip(); n2=int(sh('date +%s').strip())
        if n2<now+600: r+=' | '+sh(f'cmd alarm set-time {(now+900)*1000}').strip(); n2=int(sh('date +%s').strip())
        log(f'  step {i}: clock {time.strftime("%H:%M",time.gmtime(n2))} UTC', r[:80]); sh('am broadcast -a android.intent.action.TIME_SET'); time.sleep(4)
        nt=[l.strip() for l in sh('dumpsys notification --noredact').splitlines()]
        k=[i for i,l in enumerate(nt) if 'NotificationRecord' in l and PKG in l]
        if k: log('fired at',sh('date').strip(),[l for l in nt[k[0]:k[0]+90] if re.match(r'android\.(title|text)|channel',l)][:6]); sh('cmd statusbar expand-notifications'); time.sleep(2); return True
    return False
@step('open from notification')
def _():
    r=tap('Test Client',wait=5,must=False); log('tapped',r); time.sleep(5); return front() and has('Test Client')
@step('screens')
def _():
    sh('cmd statusbar collapse'); sh(f'am force-stop {PKG}'); start()
    for t in ['Сервис','Статистика','Ещё','Журнал']: tap(f'^{t}$'); shot('tab_'+{'Сервис':'service','Статистика':'stats','Ещё':'more','Журнал':'cal'}[t])
    return alive()
@step('stats average per day')
def _():
    tap('^Статистика$'); time.sleep(1.5); v=[x['t'] for x in nodes() if re.match(r'^<?\s?\d', x['t'] or '')][:12]; log('stats numbers:',v); return has(r'^<\s?0[,.]1$',4)
@step('month view')
def _():
    tap('^Журнал$'); tap('^Месяц$'); time.sleep(2); shot('month_top'); dump('month')
    sh('input swipe 540 1500 540 900 400'); time.sleep(1.5); shot('month_scrolled'); sh('input swipe 540 900 540 1500 400'); time.sleep(1); return alive() and front()
@step('pro without play')
def _():
    tap('^Ещё$'); tap('AirJob Pro'); time.sleep(2); shot('paywall'); tap('Навсегда'); time.sleep(3); shot('buy'); dump('buy'); r=alive(); sh('input keyevent 4'); time.sleep(1); 
    if not find('^Журнал$'): sh('input keyevent 4')
    return r
@step('phone calendar')
def _():
    tap('^Ещё$'); tap('Встречи из календаря'); time.sleep(1); shot('gcal'); dump('gcal'); sh('input keyevent 4'); return front()
@step('dark theme')
def _():
    sh('cmd uimode night yes'); time.sleep(3); sh(f'am force-stop {PKG}'); start(); shot('dark'); sh('cmd uimode night no'); time.sleep(2); return alive()
@step('large font')
def _():
    def tabh():
        # height of the month row title in the calendar body (text, so it grows with the font; tab buttons have a fixed height)
        r=[x for x in nodes() if re.match(r'^\S+ \d{4}$', x['t'] or '') and x['b'][1] > 250]
        return max((x['b'][3]-x['b'][1]) for x in r) if r else 0
    def head(): return [x['t'] for x in nodes() if x['b'][1] < 250 and re.search(r'\d{4}', x['t'] or '')]
    sh(f'am force-stop {PKG}'); start(); time.sleep(2); h1=tabh()
    sh('settings put system font_scale 1.3'); sh(f'am force-stop {PKG}'); start(); time.sleep(2); h2=tabh(); log('header at 1.3:', head()); shot('font_cal'); tap('^Ещё$'); time.sleep(1.5); shot('font_more'); sh('settings put system font_scale 1.0')
    log(f'month title height: font 1.0 -> {h1}px, font 1.3 -> {h2}px'); return alive() and h1 > 0 and h2 > h1
@step('rotation')
def _():
    sh('settings put system accelerometer_rotation 0'); sh('settings put system user_rotation 1'); time.sleep(3); shot('land'); sh('settings put system user_rotation 0'); time.sleep(2); return alive() and front()
@step('back exits cleanly')
def _():
    sh(f'am force-stop {PKG}'); start()
    for _ in range(3): sh('input keyevent 4'); time.sleep(1)
    r=front(); log('in front after 3x back:',r); log(start()); time.sleep(2); ok=has('Журнал'); log('visible after reopen:',[x['t'] or x['d'] for x in nodes() if (x['t'] or x['d'])][:25]); return ok
@step('monkey 3000')
def _():
    r=sh(f'monkey -v -p {PKG} --pct-syskeys 0 --pct-appswitch 0 --throttle 60 -s 7 --ignore-security-exceptions 3000',t=420); log(r[-600:]); return 'Events injected' in r and 'CRASH' not in r and 'ANR' not in r
lc=adb('logcat','-d','-v','time',t=60); open(f'{OUT}/logcat.txt','w').write(lc[-6000000:])
log('\n### crashes'); L=lc.splitlines()
for i,l in enumerate(L):
    if ('FATAL EXCEPTION' in l or 'ANR in' in l): 
        blk='\n'.join(L[i:i+18])
        if PKG in blk: log(blk)
log('### js console'); 
for l in sorted({re.sub(r'^.*?chromium.*?: ','',l)[:300] for l in L if 'CONSOLE' in l}): log(l)
log('\n### SUMMARY'); [log(f'{b:5}{a} {c}') for a,b,c in res]
with open(f'{OUT}/report.md','w') as f:
    ok=sum(1 for _,b,_ in res if b=='OK'); f.write(f'# AirJob emulator report\n\nAndroid {API}, Pixel 6, x86_64. Passed {ok} of {len(res)}.\n\n| # | Step | Result | Note |\n|---|---|---|---|\n')
    for i,(a,b,c) in enumerate(res,1): f.write(f'| {i} | {a} | {b} | {c.replace("|","/")} |\n')
