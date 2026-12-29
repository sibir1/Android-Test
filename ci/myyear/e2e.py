# MyYear (Годовое видео) UI test on the emulator. No sources here: it only drives the owner's test APK.
import subprocess,re,sys,time,os,traceback
import xml.etree.ElementTree as ET
API=int(sys.argv[1]); APK=sys.argv[2]; PKG=sys.argv[3]; OUT='results'; os.makedirs(OUT,exist_ok=True)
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
            o.append(dict(t=e.get('text') or '',d=e.get('content-desc') or '',c=(e.get('class') or '').split('.')[-1],p=e.get('package'),id=(e.get('resource-id') or '').split(':id/')[-1],b=b,ck=e.get('checked')))
        return o
    return []
def dump(name):
    with open(f'{OUT}/{name}.txt','w') as f:
        for x in nodes():
            if x['t'] or x['d'] or x['id']: f.write(f"{x['c']} id={x['id']} b={x['b']} t={x['t']!r} d={x['d']!r} checked={x['ck']}\n")
def find(pat,id=None,cls=None):
    r=[x for x in nodes() if x['b'][2]>x['b'][0] and x['b'][3]>x['b'][1] and (id is None or x['id']==id) and (cls is None or x['c']==cls) and (pat is None or re.search(pat,x['t']) or re.search(pat,x['d']))]
    return r[::-1]
def one(id):
    r=find(None,id=id); return r[0] if r else None
def tapxy(b): sh(f'input tap {(b[0]+b[2])//2} {(b[1]+b[3])//2}'); time.sleep(1.2)
def tap(pat=None,id=None,wait=12,must=True):
    e=time.time()+wait
    while time.time()<e:
        r=find(pat,id=id)
        if r: tapxy(r[0]['b']); return True
        time.sleep(1)
    if must: raise AssertionError(f'not found: {pat or id}')
    return False
def has(pat,wait=6,id=None):
    e=time.time()+wait
    while time.time()<e:
        if find(pat,id=id): return True
        time.sleep(1)
    return False
def stap(pat,tries=6,must=True):
    for _ in range(tries):
        if tap(pat,wait=2,must=False): return True
        sh('input swipe 540 1800 540 900 350'); time.sleep(1)
    for _ in range(tries):
        if tap(pat,wait=1,must=False): return True
        sh('input swipe 540 900 540 1800 350'); time.sleep(1)
    if must: raise AssertionError(f'not found (scrolled): {pat}')
    return False
def switch_near(pat,want=True):
    # MaterialSwitch in the same row as the text (only the switch itself has the click handler)
    for _ in range(6):
        t=find(pat)
        if t: break
        sh('input swipe 540 1800 540 900 350'); time.sleep(1)
    assert t, f'row not found: {pat}'
    y=(t[0]['b'][1]+t[0]['b'][3])//2
    s=[x for x in nodes() if x['c'].endswith('Switch') and x['b'][1]-60<y<x['b'][3]+60]
    assert s, f'switch not found near {pat}'
    if (s[0]['ck']=='true')!=want: tapxy(s[0]['b']); time.sleep(1)
    s=[x for x in nodes() if x['c'].endswith('Switch') and x['b'][1]-60<y<x['b'][3]+60]
    log(f'switch "{pat}": checked={s[0]["ck"] if s else "?"}'); return bool(s) and (s[0]['ck']=='true')==want
def hidekb():
    if 'mInputShown=true' in sh('dumpsys input_method'): sh('input keyevent 4'); time.sleep(1.5)
def alive(): return bool(sh(f'pidof {PKG}').strip())
def resumed(): return ''.join(l for l in sh('dumpsys activity activities').splitlines() if 'ResumedActivity' in l)
def front(): return PKG in resumed()
def calm():
    if find('responding'): tap('^(Wait|Подождать)$',wait=2,must=False)
def allow():
    return tap(r'^(Allow|ALLOW|While using the app|Only this time|Разрешить|При использовании приложения)$',wait=4,must=False)
def start(wait=5):
    sh('am force-stop com.google.android.apps.photos'); r=sh(f'am start -W -n {PKG}/com.denis.godovoevideo.MainActivity'); time.sleep(wait); return re.findall(r'(LaunchState|TotalTime|Status): (\S+)',r)
def home():
    if not front(): sh('am force-stop com.google.android.apps.photos'); time.sleep(1)
    for _ in range(4):
        if one('recordBtn'): return True
        sh('input keyevent 4'); time.sleep(1.2)
    start(); return bool(one('recordBtn'))
def counter():
    c=one('counter'); return int(re.sub(r'\D','',c['t']) or 0) if c else -1
def pill_check(tag):
    p=one('diaryTitle'); g=one('settings'); W=int(re.findall(r'(\d+)x\d+',sh('wm size'))[-1])
    assert p and g, 'diary button or settings gear not found'
    pb,gb=p['b'],g['b']; overlap=not (pb[2]<=gb[0] or gb[2]<=pb[0])
    log(f'[{tag}] diary button {pb} text={p["t"]!r} desc={p["d"]!r} | gear {gb} | overlap={overlap} | screen w={W}')
    return p,g,overlap,W
def alarms():
    now=int(sh('date +%s').strip()); o=[]
    for l in sh('dumpsys alarm').splitlines():
        if 'Alarm{' in l and PKG in l:
            m=re.search(r'(?:origWhen|when) (\d{13})',l)
            if m and now-60<int(m[1])/1000<now+6*86400: o.append(int(m[1])//1000)
    return sorted(set(o))
def notif():
    nt=[l.strip() for l in sh('dumpsys notification --noredact').splitlines()]
    k=[i for i,l in enumerate(nt) if 'NotificationRecord' in l and f'pkg={PKG} ' in l+' ']
    return [l for i in k for l in nt[i:i+80] if re.match(r'android\.(title|text)=|channel=',l)][:8] if k else []
res=[]
def step(name):
    def deco(f):
        log('\n###',name); calm()
        try: r=f(); res.append((name,'OK' if r is not False else 'FAIL',''))
        except Exception as e: res.append((name,'FAIL',str(e)[:200])); log(traceback.format_exc()[-800:])
        shot(re.sub(r'\W+','_',name))
        if res[-1][1]=='FAIL': dump(f'{n[0]:02d}-dump')
        log('   ->',res[-1][1]); return f
    return deco

adb('logcat','-c'); sh('settings put system screen_off_timeout 1800000'); sh('settings put global hide_error_dialogs 1')
log('API',API,sh('getprop ro.build.version.release').strip(),'package',PKG)
log('cameras:',[l.strip() for l in sh('dumpsys media.camera').splitlines() if re.search(r'Camera \d|Facing|Device \d+ is', l)][:8])

@step('install')
def _():
    log(adb('install','-r','-t',APK,t=240).strip()[-200:])
    v=re.findall(r'versionName=\S+|versionCode=\d+',sh(f'dumpsys package {PKG}')); log('installed',v[:2])
    log(sh(f'cmd locale set-app-locales {PKG} --user 0 --locales ru').strip() or 'app locale ru')
    return '1.3.10' in ' '.join(v)
@step('first start and onboarding')
def _():
    log('start',start(4)); shot('onboarding_1')
    pages=0; over=False
    for i in range(8):
        ns=nodes(); perm=any(x['id']=='permission_message' for x in ns); onb=any(re.search(r'^(Далее|Next)$|Начать мой год|Start my year',x['t']) for x in ns)
        if perm and onb: over=True; log('BUG: permission dialog over the welcome page',i+1); shot('perm_over_welcome'); break
        if perm or any(x['id']=='recordBtn' for x in ns): break
        if tap(r'(Начать мой год|Start my year)',wait=2,must=False): pages+=1; time.sleep(2); continue
        if tap(r'^(Далее|Next)$',wait=3,must=False): pages+=1; shot(f'onboarding_{i+2}'); continue
    log('onboarding buttons pressed:',pages); time.sleep(1); return (not over) and pages>=4 and bool(find(None,id='permission_message') or one('recordBtn'))
@step('permissions camera, mic, notifications')
def _():
    k=0
    for _ in range(4):
        if allow(): k+=1; time.sleep(1)
    g=sh(f'dumpsys package {PKG}'); got={p:(f'{p}: granted=true' in g) for p in ['android.permission.CAMERA','android.permission.RECORD_AUDIO','android.permission.POST_NOTIFICATIONS']}
    log('allowed dialogs:',k,got)
    # app language Russian (set after the first start: before it the system setting did not stick)
    log(sh(f'cmd locale set-app-locales {PKG} --user 0 --locales ru').strip() or 'app locale ru'); sh(f'am force-stop {PKG}'); start()
    log('locale now:',sh(f'cmd locale get-app-locales {PKG} --user 0').strip()); return all(got.values())
@step('main screen')
def _():
    ok=has(None,wait=10,id='recordBtn'); r=one('recordBtn'); s=one('status')
    log('record:',r and r['t'],'| status:',s and s['t'],'| counter:',counter(),'| streak:',(one('streak') or {}).get('t'))
    return ok and alive()
@step('1.3.10 diary button: visible, does not overlap gear')
def _():
    p,g,ov,W=pill_check('ru, font 1.0'); return (not ov) and '▾' in p['t'] and p['b'][0] < W//2
@step('diary list in Free: new diary offers Pro')
def _():
    tap(id='diaryTitle'); time.sleep(1); shot('diary_list'); ok=has('Дневники',3) and has('Новый дневник',3) and has('Переименовать текущий',3)
    tap('Новый дневник'); time.sleep(1.5); shot('pro_offer'); pro=has(r'Pro',4); log('pro offer text:',[x['t'] for x in nodes() if 'Pro' in x['t']][:3])
    tap(r'^(Не сейчас|Позже)$',wait=3,must=False); home(); return ok and pro
@step('settings: version 1.3.10')
def _():
    tap(id='settings'); time.sleep(1.5); shot('settings'); stap(r'О приложении'); time.sleep(1); stap(r'MyYear.*1\.3\.10',must=False)
    v=[x['t'] for x in nodes() if '1.3.10' in x['t']]; log('footer:',v); return bool(v)
@step('test mode on')
def _():
    return switch_near(r'^Тестовый режим$',True)
@step('record clip 1 with emulator camera')
def _():
    home(); c0=counter(); tap(id='recordBtn'); time.sleep(4); allow(); shot('capture_preview')
    assert has(r'Записать',10,id='record'), 'record button not shown: '+str([x['t'] for x in nodes() if x['t']][:10])
    tap(id='record'); time.sleep(3); shot('capture_recording'); e=time.time()+60; saved=False
    while time.time()<e:
        if one('recordBtn'): saved=True; break
        if find(r'не удалось|Не удалось|недоступна|прервалась|повреждённой'): break
        time.sleep(2)
    msgs=[x['t'] for x in nodes() if x['t']][:12]; log('after record:',msgs); time.sleep(2); c1=counter(); log(f'counter {c0} -> {c1}')
    return saved and c1==c0+1
for k in (2,3):
    @step(f'record clip {k}')
    def _():
        home(); c0=counter(); tap(id='recordBtn'); time.sleep(4); tap(id='record',wait=10); e=time.time()+60
        while time.time()<e and not one('recordBtn'): time.sleep(2)
        time.sleep(2); c1=counter(); log(f'counter {c0} -> {c1}'); return c1==c0+1
@step('year grid and stats after 3 clips')
def _():
    home(); log('counterSub:',(one('counterSub') or {}).get('t'),'| moments:',(one('moments') or {}).get('t'),'| streak:',(one('streak') or {}).get('t'))
    sh('input swipe 540 1800 540 800 400'); time.sleep(1); shot('grid'); sh('input swipe 540 800 540 1800 400'); return counter()==3
@step('film from test clips (3 videos)')
def _():
    home(); tap(id='settings'); time.sleep(1); tap(r'^Годовой фильм$'); time.sleep(3); shot('compile')
    stap(r'Тест'); time.sleep(1.5); shot('compile_confirm'); log('dialog:',[x['t'] for x in nodes() if x['t']][:8])
    tap(r'^Собрать$',wait=6); e=time.time()+600; r=None
    while time.time()<e:
        sh('input swipe 540 900 540 1800 300')
        if find(r'Готово! Фильм в галерее|✅'): r=True; break
        if find(r'^❌|не удалась|Не удалось собрать'): r=False; break
        time.sleep(10)
    log('compile result:',[x['t'] for x in nodes() if x['t']][:14]); shot('compile_done')
    if r: tap(r'Смотреть',wait=4,must=False); time.sleep(5); shot('film_player'); log('player:',resumed()[-120:]); sh('input keyevent 4'); time.sleep(1); sh('am force-stop com.google.android.apps.photos'); time.sleep(1); log('after closing player:',resumed()[-90:])
    return bool(r)
@step('rename diary to a long name: button cut, no overlap')
def _():
    home(); tap(id='diaryTitle'); tap('Переименовать текущий'); time.sleep(1)
    e=[x for x in nodes() if x['c']=='EditText']; assert e, 'name field not found'
    tapxy(e[0]['b']); sh('input keyevent 123'); [sh('input keyevent 67') for _ in range(14)]
    sh("input text 'VeryLongDiaryNameToCheckTheButtonEllipsis1234567890'"); time.sleep(.5); hidekb(); tap(r'^Готово$'); time.sleep(2)
    p,g,ov,W=pill_check('long name'); shot('long_name'); return (not ov) and 'VeryLong' in p['t'] and p['b'][2] <= W
@step('Pro for testing: new diary "Dog"')
def _():
    home(); tap(id='settings'); time.sleep(1); tap(r'^Pro$'); time.sleep(1.5); ok=switch_near(r'Pro для проверки',True); home()
    tap(id='diaryTitle'); tap('Новый дневник'); time.sleep(1.5); e=[x for x in nodes() if x['c']=='EditText']; assert e, 'name field not found'
    tapxy(e[0]['b']); sh("input text 'Dog'"); hidekb(); tap(r'^Готово$'); time.sleep(2); shot('diary_created'); tap(r'^(OK|ОК)$',wait=4,must=False); time.sleep(1)
    p,g,ov,W=pill_check('diary Dog'); return ok and 'Dog' in p['t'] and not ov
@step('switch back to main diary')
def _():
    tap(id='diaryTitle'); time.sleep(1); shot('diary_list_2'); tap('VeryLong'); time.sleep(2); p,g,ov,W=pill_check('back to main'); return 'VeryLong' in p['t'] and counter()==3
@step('large font 1.3: diary button')
def _():
    sh('settings put system font_scale 1.3'); sh(f'am force-stop {PKG}'); start(); p,g,ov,W=pill_check('font 1.3'); shot('font_13')
    sh('settings put system font_scale 1.0'); return not ov
@step('Hebrew (RTL): diary button at the start')
def _():
    log(sh(f'cmd locale set-app-locales {PKG} --user 0 --locales he').strip()); sh(f'am force-stop {PKG}'); start(); time.sleep(1); shot('hebrew_main')
    p,g,ov,W=pill_check('he RTL'); ok=(not ov) and p['b'][2] > W//2 and p['b'][0] > g['b'][0]
    log(sh(f'cmd locale set-app-locales {PKG} --user 0 --locales ru').strip()); sh(f'am force-stop {PKG}'); start(); return ok
@step('test mode off, daily notification planned')
def _():
    home(); tap(id='settings'); time.sleep(1); stap(r'О приложении'); ok=switch_near(r'^Тестовый режим$',False); home(); time.sleep(2)
    a=alarms(); log('alarms (UTC):',[time.strftime('%d.%m %H:%M',time.gmtime(x)) for x in a]); log('status:',(one('status') or {}).get('t')); return ok and bool(a)
@step('daily notification fires (clock moved forward)')
def _():
    log(adb('root').strip()); time.sleep(5); adb('wait-for-device'); sh('settings put global auto_time 0'); sh('settings put global auto_time_zone 0'); log('before',sh('date').strip())
    for i in range(24):
        a=alarms(); now=int(sh('date +%s').strip()); to=(a[0]+30) if a and a[0]>now else now+6*3600
        r=sh(f'date @{to}').strip(); n2=int(sh('date +%s').strip())
        if n2<to-60: r+=' | '+sh(f'cmd alarm set-time {to*1000}').strip()
        log(f'  try {i}: clock {sh("date").strip()}', r[:60]); sh('am broadcast -a android.intent.action.TIME_SET'); time.sleep(6)
        nt=notif()
        if nt: log('notification:',nt); sh('cmd statusbar expand-notifications'); time.sleep(2); shot('notification'); return True
    return False
@step('open from notification: record window open')
def _():
    r=tap(r'Время для видео|MyYear|Сними',wait=6,must=False); log('tapped notification:',r); time.sleep(5); act=resumed(); log('opened:',act[-110:])
    cam=one('record'); log('camera record button:',cam and cam['t']); sh('cmd statusbar collapse')
    return front() and 'CaptureActivity' in act and bool(cam)
@step('rotation')
def _():
    sh('settings put system accelerometer_rotation 0'); sh('settings put system user_rotation 1'); time.sleep(3); shot('land'); sh('settings put system user_rotation 0'); time.sleep(2); return alive()
@step('back exits cleanly, reopen keeps data')
def _():
    sh(f'am force-stop {PKG}'); start()
    for _ in range(3): sh('input keyevent 4'); time.sleep(1)
    r=front(); log('in front after 3x back:',r); start(); time.sleep(2); c=counter(); log('counter after reopen:',c); return (not r) and c==3
@step('monkey 2000')
def _():
    r=sh(f'monkey -v -p {PKG} --pct-syskeys 0 --pct-appswitch 0 --throttle 80 -s 7 --ignore-security-exceptions 2000',t=420); log(r[-600:]); return 'Events injected' in r and 'CRASH' not in r and 'ANR' not in r

lc=adb('logcat','-d','-v','time',t=60); open(f'{OUT}/logcat.txt','w').write(lc[-6000000:])
log('\n### crashes'); L=lc.splitlines()
for i,l in enumerate(L):
    if ('FATAL EXCEPTION' in l or 'ANR in' in l):
        blk='\n'.join(L[i:i+20])
        if PKG in blk: log(blk)
log('\n### SUMMARY'); [log(f'{b:5}{a} {c}') for a,b,c in res]
with open(f'{OUT}/report.md','w') as f:
    ok=sum(1 for _,b,_ in res if b=='OK'); f.write(f'# MyYear emulator report\n\nAndroid {API}, Pixel 6, x86_64, package {PKG}. Passed {ok} of {len(res)}.\n\n| # | Step | Result | Note |\n|---|---|---|---|\n')
    for i,(a,b,c) in enumerate(res,1): f.write(f'| {i} | {a} | {b} | {c.replace("|","/")} |\n')
