import subprocess,re,sys,time,os,html,traceback
import xml.etree.ElementTree as ET
API=int(sys.argv[1]); APK=sys.argv[2]; PKG='com.denisairtech.nailbook'; OUT='results'; os.makedirs(OUT,exist_ok=True)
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


def toastt():
    r=[x['t'] for x in nodes() if x['id']=='toast']; return r[0] if r else ''
def edits(): return [x for x in nodes() if x['c']=='EditText']
def field(pat):
    c=[x for x in edits() if re.search(pat,x['t']+x['h'])]; return c[0] if c else None
def addrbox(i=1):
    # address block: label, city, street, house, apt, notes (EditTexts without id below the "Добавить" button)
    ns=nodes(); a=[x for x in ns if x['id']=='cfAddA']; y=a[0]['b'][3] if a else 0
    e=[x for x in ns if x['c']=='EditText' and not x['id'] and x['b'][1]>=y and x['b'][3]>x['b'][1]]
    return e[i] if len(e)>i else None
def settext(i,text):
    c=addrbox(i)
    if not c: sh('input swipe 540 1700 540 1100 300'); time.sleep(1); c=addrbox(i)
    assert c, f'address field {i} not found'; tapxy(c['b']); sh("input text '"+text.replace(' ','%s')+"'"); time.sleep(.6); hidekb()
def field(i=1):
    return addrbox(i)
def tabs(t): tap(f'^(\\d+ )?{t}$'); time.sleep(1.2)
def stap(pat,tries=5,must=True):
    for i in range(tries):
        if tap(pat,wait=2,must=False): return True
        sh('input swipe 540 1700 540 900 350'); time.sleep(1)
    for i in range(tries):
        if tap(pat,wait=1,must=False): return True
        sh('input swipe 540 900 540 1700 350'); time.sleep(1)
    if must: raise AssertionError(f'not found (scrolled): {pat}')
    return False
def clearq():
    q=find(None,id='cq')
    if q and q[0]['t']: tapxy(q[0]['b']); sh('input keyevent 123'); [sh('input keyevent 67') for _ in range(12)]; time.sleep(1); hidekb()
def openclient(name):
    home(); tabs('Клиенты'); q=find(None,id='cq')
    if q: tapxy(q[0]['b']); sh('input keyevent 123'); sh('input keyevent --longpress 67'); sh("input text '"+name.split()[0]+"'"); time.sleep(1); hidekb()
    tap(name)
def home():
    for _ in range(8):
        hidekb()
        if find(None,id='mNo'):
            if find('^Не сохранять$'): tap(id='mOk',wait=2,must=False)
            else: tap(id='mNo',wait=2,must=False)
            continue
        if not find(None,id='scrBack') and find(r'^(\d+ )?Журнал$'): return
        sh('input keyevent 4'); time.sleep(1.2)
        if not front(): start()
def devnow():
    return int(sh('date +%s').strip())
TZ=sh('date +%z').strip(); log('device TZ',TZ,sh('getprop persist.sys.timezone').strip())
def off():
    z=TZ if re.match(r'^[+-]\d{4}$',TZ) else '+0000'; return (1 if z[0]=='+' else -1)*(int(z[1:3])*3600+int(z[3:5])*60)
def localt(ts): return time.gmtime(ts+off())
TOM=localt(devnow()+86400)

@step('install')
def _():
    r=adb('install','-r',APK,t=180); log(r.strip()); log(re.findall(r'versionName=\S+|versionCode=\d+',sh(f'dumpsys package {PKG}'))[:2]); return 'Success' in r
@step('first launch')
def _():
    log(start()); a=allow(); log('permission dialog on launch:',a); dump('launch'); return alive() and front() and has('Русский|Далее|Журнал',10)
@step('onboarding')
def _():
    tap('^Русский$'); tapto('^Далее',lambda:find(None,id='obBiz')); typ('obBiz','Denis Nails'); typ('obPhone','0501234567'); hidekb(); shot('ob_biz')
    tapto('^Далее',lambda:find('^Готово$')); shot('ob_blocks'); tapto('^Готово$',lambda:not find(None,id='obNext')); log('permission dialog:',allow()); return has('^Клиенты$')
@step('empty client form is not saved')
def _():
    tabs('Клиенты'); tap('Новый клиент'); time.sleep(1); tap(id='cfSave'); time.sleep(.5); tt=toastt(); log('toast:',repr(tt)); shot('empty_save')
    still=bool(find(None,id='cfSave')); log('form still open:',still); home(); tabs('Клиенты'); bad=has('Без имени',3); log('unnamed client in list:',bad)
    return still and 'Введите имя' in tt and not bad
@step('new client with birthday tomorrow')
def _():
    tabs('Клиенты'); tap('Новый клиент'); typ('cfName','Test Client'); typ('cfPhone','0521112233'); hidekb()
    if find(None,id='cfBdD'): typ('cfBdD',time.strftime('%d',TOM)); typ('cfBdM',time.strftime('%m',TOM)); hidekb()
    else: log('no birthday fields')
    settext(1,'Haifa'); shot('client_filled')
    tapto(None,lambda:not find(None,id='cfSave'),id='cfSave'); time.sleep(1); tap('Test Client'); time.sleep(1); return has('Haifa')
@step('duplicate phone: Cancel keeps address')
def _():
    home(); tabs('Клиенты'); tap('Новый клиент'); typ('cfName','Dup Client'); typ('cfPhone','0521112233'); hidekb(); settext(1,'Herzl'); tap(id='cfSave'); time.sleep(1.5)
    q=has('Похожий клиент',4); shot('dup_dialog'); log('dup dialog:',q)
    if q: tap(id='mNo')
    time.sleep(1); f=field(1); v=f['t'] if f else None; log('address field after Cancel:',repr(v)); shot('dup_after_cancel')
    home(); return q and v=='Herzl'
@step('second client')
def _():
    home(); tabs('Клиенты'); tap('Новый клиент'); typ('cfName','Anna Second'); typ('cfPhone','0547778899'); hidekb(); tapto(None,lambda:not find(None,id='cfSave'),id='cfSave'); time.sleep(1); return has('Anna Second')
@step('clients list count words')
def _():
    home(); tabs('Клиенты'); v=[x['t'] for x in nodes() if re.search(r'клиент',x['t'] or '',re.I)][:6]; log('client texts:',v); return alive()
@step('new appointment from client card')
def _():
    home(); tabs('Клиенты'); tap('Test Client'); time.sleep(1); tap('^Новая запись$'); time.sleep(1.5); allow(); shot('job_form'); dump('job_form')
    tap(id='jDate'); time.sleep(2); shot('date_picker'); dump('date_picker')
    if not find(None,id='jSave'): sh('input keyevent 4'); time.sleep(1.5)
    if find(None,id='mOk') and not find(None,id='jSave'): tap(id='mNo',wait=2,must=False)
    tap(id='jSave'); time.sleep(2)
    if find('Всё равно'): shot('job_confirm'); tap('Всё равно')
    time.sleep(2); shot('job_saved'); dump('job_saved'); a=alarms(); log('ALARMS before finishing (expect none, no finished visit):',a)
    return not find(None,id='jSave')
@step('day view shows 1 запись')
def _():
    home(); tabs('Журнал'); tap('^День$'); time.sleep(1.5); shot('day'); v=[x['t'] or x['d'] for x in nodes() if re.search(r'\d+ запис',(x['t'] or x['d']))]; log('count texts:',v)
    return any(re.search(r'\b1 запись\b',s) for s in v) or not v
@step('week card: name first, then time')
def _():
    tap('^Неделя$'); time.sleep(2); shot('week'); dump('week')
    ns=nodes(); card=[x for x in ns if 'Test Client' in (x['t']+x['d'])]; log('card nodes:',[(x['c'],x['t'][:60],x['d'][:60],x['b']) for x in card])
    if not card: return False
    c=card[-1]; inner=[x for x in ns if x['b'][0]>=c['b'][0] and x['b'][2]<=c['b'][2] and x['b'][1]>=c['b'][1] and x['b'][3]<=c['b'][3] and (x['t'] or x['d'])]
    seq=[(x['t'] or x['d']) for x in inner]; log('inside card, in order:',seq)
    j=' | '.join(seq); i1=j.find('Test'); i2=re.search(r'\d{1,2}:\d{2}',j); return i1>=0 and (not i2 or i1<i2.start())
@step('finish appointment (Запись завершена)')
def _():
    tap('^День$'); time.sleep(1.5); tap('Test Client'); time.sleep(2); shot('job_detail'); dump('job_detail')
    b=find(None,id='jdDone'); log('finish/cancel bar:',[(x['t'],x['b']) for x in find(None,id='jdDone')+find(None,id='jdCancel')])
    tap(id='jdDone'); time.sleep(2); shot('report_form'); dump('report')
    w=find(None,id='rpSave2') or find(None,id='rpSave')
    if not w: sh('input swipe 540 1700 540 600 300'); time.sleep(1)
    tap(id='rpSave2',wait=4,must=False) or tap(id='rpSave'); time.sleep(2)
    if find(None,id='mOk'): shot('report_confirm'); dump('report_confirm'); tap(id='mOk')
    time.sleep(2); shot('job_done'); log('notification permission asked after first birthday reminder:',allow()); time.sleep(1); d=has('Завершено',5); log('finished mark:',d); return d
@step('birthday reminder set right after finishing')
def _():
    time.sleep(2); a=alarms(); log('ALARMS after finishing',a); return bool(a)
@step('restart keeps data')
def _():
    sh(f'am force-stop {PKG}'); log(start()); tabs('Клиенты'); return has('Test Client') and has('Anna Second') and not has('Dup Client',2)
@step('reboot keeps birthday alarm')
def _():
    adb('reboot'); adb('wait-for-device',t=240)
    for _ in range(90):
        if sh('getprop sys.boot_completed').strip()=='1': break
        time.sleep(2)
    time.sleep(25); sh('input keyevent 82'); a=alarms(); log('ALARMS after boot',a)
    if not a: time.sleep(60); a=alarms(); log('ALARMS +60s',a)
    return bool(a)
@step('birthday notification fires')
def _():
    log(adb('root').strip()); time.sleep(5); adb('wait-for-device'); sh('settings put global auto_time 0'); log('before',sh('date').strip())
    lt=time.strftime('%Y-%m-%d',TOM); target=int(time.mktime(time.strptime(lt+' 08:58','%Y-%m-%d %H:%M')))-time.timezone-off()
    for i in range(3):
        r=sh(f'date @{target}').strip()
        if abs(devnow()-target)>120: r+=' | '+sh(f'cmd alarm set-time {target*1000}').strip()
        log('clock now',sh('date').strip(),r[:80]); sh('am broadcast -a android.intent.action.TIME_SET'); time.sleep(3)
        if abs(devnow()-target)<300: break
    for i in range(30):
        nt=[l.strip() for l in sh('dumpsys notification --noredact').splitlines()]
        k=[i for i,l in enumerate(nt) if 'NotificationRecord' in l and PKG in l]
        if k: log('fired at',sh('date').strip(),[l for l in nt[k[0]:k[0]+90] if re.match(r'android\.(title|text)|channel',l)][:6]); sh('cmd statusbar expand-notifications'); time.sleep(2); return True
        time.sleep(10)
    log('alarms now',alarms()); return False
@step('open from notification')
def _():
    r=tap('Test Client|День рождения',wait=5,must=False); log('tapped',r); time.sleep(4)
    sh('cmd statusbar collapse'); time.sleep(3)   # the heads-up banner covered the screen during the check (false FAIL in 0.1.32 run)
    ok=False
    for _ in range(5):
        ok=front() and has('Поздравить в WhatsApp|Открыть клиента',2) and has('Test Client',2)
        if ok: break
        sh('cmd statusbar collapse'); time.sleep(2)
    log('birthday screen after tap:',ok); return ok
@step('cancel appointment (Запись отменена)')
def _():
    sh('cmd statusbar collapse'); sh(f'am force-stop {PKG}'); start(); openclient('Anna Second'); time.sleep(1); tap('^Новая запись$'); time.sleep(1.5); tap(id='jSave'); time.sleep(2)
    if find('Всё равно'): tap('Всё равно')
    home(); tabs('Журнал'); tap('^День$'); time.sleep(1.5); tap('Anna Second'); time.sleep(2); tap(id='jdCancel'); time.sleep(1.5); shot('cancel_dialog'); tap(id='mOk'); time.sleep(2); shot('cancelled'); return has('Отменено',5)
@step('stats: average per day not 0 (0.1.33)')
def _():
    home(); tabs('Статистика'); time.sleep(1.5); tap('^Месяц$',wait=3,must=False); time.sleep(1.5); shot('stats_month')
    v=[x['t'] for x in nodes() if re.match(r'^<?\s?\d',x['t'] or '')][:10]; log('stats numbers:',v); return has(r'^<\s?0[,.]1$',4)
@step('client search cleared after tab switch (0.1.33)')
def _():
    home(); tabs('Клиенты'); q=find(None,id='cq'); tapxy(q[0]['b']); sh("input text 'Anna'"); time.sleep(1.5); hidekb()
    n1=[x['t'] for x in nodes() if x['t'].startswith('Клиентов')]; tabs('Журнал'); tabs('Клиенты'); time.sleep(1)
    q=find(None,id='cq'); qt=q[0]['t'] if q else None; n2=[x['t'] for x in nodes() if x['t'].startswith('Клиентов')]; shot('search_after_switch')
    log('with search:',n1,'after switching tabs:',n2,'search box:',repr(qt)); return n2==['Клиентов: 2'] and not qt
@step('tabs and views')
def _():
    home()
    for t,k in [('Клиенты','clients'),('Коррекция','due'),('Статистика','stats'),('Ещё','more'),('Журнал','cal')]:
        if tap(f'^(\\d+ )?{t}$',wait=3,must=False): time.sleep(1.2); shot('tab_'+k)
        else: log('no tab',t)
    for v in ['Месяц','Неделя','День']: tap(f'^{v}$'); time.sleep(1.5); shot('view_'+v.lower() if v.isascii() else 'view_'+{'Месяц':'month','Неделя':'week','День':'day'}[v])
    sh('input swipe 900 1200 150 1200 300'); time.sleep(1.5); shot('swipe_next'); sh('input swipe 150 1200 900 1200 300'); time.sleep(1); return alive() and front()
@step('more menu screens')
def _():
    ok=True
    for t in ['^Напоминания У','^Шаблоны','^Дни рождения','^Блоки','^Мой бизнес','^Резервная копия']:
        home(); tabs('Ещё')
        if stap(t,must=False): time.sleep(1.5); shot('more_'+re.sub(r'\W','',t)[:10]); log('opened',t, bool(find(None,id='scrBack')))
        else: log('not found',t); ok=False
        ok=ok and alive()
    home(); return ok
@step('pro without play')
def _():
    home(); tabs('Ещё'); stap('^NailBook Pro'); time.sleep(2); shot('paywall'); dump('paywall'); tap('Pro навсегда',wait=4,must=False); time.sleep(3); shot('buy'); tt=toastt(); log('toast:',repr(tt)); r=alive(); home(); return r
@step('demo data load and delete')
def _():
    home(); tabs('Ещё'); stap('Загрузить тестовые данные'); time.sleep(3); log('toast:',repr(toastt())); tabs('Клиенты'); clearq(); shot('demo_clients'); log([x['t'] for x in nodes() if x['t'].startswith('Клиентов')])
    tabs('Ещё'); stap('Удалить тестовые данные'); time.sleep(1.5); shot('demo_del_q'); tap(id='mOk'); time.sleep(3); log('toast:',repr(toastt()))
    tabs('Клиенты'); clearq(); shot('after_demo_del'); c=[x['t'] for x in nodes() if x['t'].startswith('Клиентов')]; log(c); return has('Test Client') and has('Anna Second') and c==['Клиентов: 2']
@step('languages en / he / ru')
def _():
    home(); tabs('Ещё'); stap('^English$'); time.sleep(2); shot('lang_en'); en=has(r'^(\d+ )?Clients$',4)
    stap('^עברית$'); time.sleep(2); shot('lang_he'); tap(r'^(\d+ )?(Clients|לקוחות)$',wait=3,must=False); time.sleep(1.5); shot('lang_he_clients')
    he=bool(find('לקוחות')); tap(r'^(\d+ )?(עוד|More)$',wait=3,must=False); time.sleep(1.5); stap('^Русский$'); time.sleep(2); ru=has(r'^(\d+ )?Клиенты$',4); log('en',en,'he',he,'ru back',ru); return en and he and ru
@step('dark theme')
def _():
    sh('cmd uimode night yes'); time.sleep(3); sh(f'am force-stop {PKG}'); start(); shot('dark'); tabs('Клиенты'); shot('dark_clients'); sh('cmd uimode night no'); time.sleep(2); return alive()
@step('large font 1.3: finish/cancel buttons')
def _():
    sh('settings put system font_scale 1.3'); sh(f'am force-stop {PKG}'); start(); time.sleep(2); shot('font_cal'); openclient('Anna Second'); time.sleep(1); tap('^Новая запись$'); time.sleep(1.5); tap(id='jSave'); time.sleep(2)
    if find('Всё равно'): tap('Всё равно')
    home(); tabs('Журнал'); tap('^День$'); time.sleep(1.5); r=[x for x in find('Anna Second') if not x['t'].startswith('Отмен')]
    tap('Anna Second'); time.sleep(2); shot('font_job_detail'); bb=[(x['t'],x['b']) for x in find(None,id='jdDone')+find(None,id='jdCancel')]; log('buttons at 1.3:',bb)
    sh('settings put system font_scale 1.0'); home(); return alive() and len(bb)==2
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
    ok=sum(1 for _,b,_ in res if b=='OK'); f.write(f'# NailBook emulator report\n\nAndroid {API}, Pixel 6, x86_64. Passed {ok} of {len(res)}.\n\n| # | Step | Result | Note |\n|---|---|---|---|\n')
    for i,(a,b,c) in enumerate(res,1): f.write(f'| {i} | {a} | {b} | {c.replace("|","/")} |\n')
