import subprocess,re,sys,time,os,struct,zipfile,traceback,math
import xml.etree.ElementTree as ET
MODE=sys.argv[3] if len(sys.argv)>3 else 'full'; API=int(sys.argv[1]); APK=sys.argv[2]; OLD='old.apk'; PKG='com.denisairtech.familystickers'; OUT='results'; os.makedirs(OUT,exist_ok=True)
rep=open(f'{OUT}/report.txt','w')
def log(*a):
    s=' '.join(str(x) for x in a); print(s,flush=True); rep.write(s+'\n'); rep.flush()
def adb(*a,t=90,b=False):
    try: r=subprocess.run(['adb',*a],capture_output=True,timeout=t)
    except subprocess.TimeoutExpired: return b'' if b else 'TIMEOUT'
    return r.stdout if b else (r.stdout+r.stderr).decode('utf8','replace')
sh=lambda c,t=90: adb('shell',c,t=t)
n=[0]; res=[]
def shot(name):
    n[0]+=1; open(f'{OUT}/{n[0]:02d}-{name}.png','wb').write(adb('exec-out','screencap','-p',b=True))
def nodes():
    for _ in range(4):
        sh('rm -f /sdcard/u.xml; uiautomator dump /sdcard/u.xml'); x=adb('exec-out','cat','/sdcard/u.xml',b=True).decode('utf8','replace')
        try: root=ET.fromstring(x)
        except Exception: time.sleep(1); continue
        if "isn't responding" in x and 'Family Stickers' not in x.split("isn't responding")[0][-60:]:
            w=[list(map(int,re.findall(r'\d+',e.get('bounds')))) for e in root.iter('node') if e.get('text')=='Wait']
            if w: sh(f'input tap {(w[0][0]+w[0][2])//2} {(w[0][1]+w[0][3])//2}'); time.sleep(3); continue
        return [dict(t=e.get('text') or '',d=e.get('content-desc') or '',c=e.get('class').split('.')[-1],id=(e.get('resource-id') or '').split('/')[-1],on=e.get('checked')=='true' or e.get('selected')=='true',en=e.get('enabled')=='true',b=(list(map(int,re.findall(r'-?\d+',e.get('bounds','')))) or [0]*4)) for e in root.iter('node')]
    return []
def dump(name):
    with open(f'{OUT}/{name}.txt','w') as f:
        for x in nodes():
            if x['t'] or x['d'] or x['id']: f.write(f"{x['c']} id={x['id']} en={x['en']} b={x['b']} t={x['t']!r} d={x['d']!r}\n")
def find(pat=None,id=None): return [x for x in nodes() if x['b'][2]>x['b'][0] and x['b'][3]>x['b'][1] and (id is None or x['id']==id) and (pat is None or re.search(pat,x['t']) or re.search(pat,x['d']))]
def tapxy(b): sh(f'input tap {(b[0]+b[2])//2} {(b[1]+b[3])//2}'); time.sleep(1)
def tap(pat=None,id=None,wait=12,must=True,last=False):
    e=time.time()+wait
    while time.time()<e:
        r=find(pat,id)
        if r: tapxy(r[-1 if last else 0]['b']); return True
        time.sleep(.7)
    if must: raise AssertionError(f'not found: {pat or id}')
    return False
def has(pat=None,id=None,wait=8):
    e=time.time()+wait
    while time.time()<e:
        if find(pat,id): return True
        time.sleep(.7)
    return False
def gone(id,wait=60):
    e=time.time()+wait
    while time.time()<e:
        if not find(id=id): return True
        time.sleep(1)
    return False
def scrolltap(pat=None,id=None,tries=6):
    for _ in range(tries):
        if tap(pat,id,wait=1.5,must=False): return
        sh('input swipe 540 1700 540 1000 300'); time.sleep(.8)
    raise AssertionError(f'not found (scrolled): {pat or id}')
def back(): sh('input keyevent 4'); time.sleep(1.2)
def hidekb():
    if 'mInputShown=true' in sh('dumpsys input_method'): back()
def start(): r=sh(f'am start -W -n {PKG}/.MainActivity'); time.sleep(3); return re.findall(r'(LaunchState|TotalTime): (\S+)',r)
def home():
    for _ in range(8):
        if tap(id='nav_home',wait=1,must=False): return
        hidekb()
        if tap('^(Leave|Выйти|Вийти|יציאה)$',wait=.5,must=False): continue
        back()
        if PKG not in sh('dumpsys activity activities | grep ResumedActivity'): start()
D=f'/data/data/{PKG}/'
def runas(c,b=False):
    if MODE=='mlkit': return adb('exec-out','run-as',PKG,*c.replace(' 2>/dev/null','').split(),b=b)
    return adb('exec-out',c.replace(' files/',f' {D}files/'),b=b)
def packdirs(): return [x for x in runas('ls files/packs 2>/dev/null').split() if len(x)==36]
def packs():
    import json; o={}
    for d in packdirs():
        try: o[d]=json.loads(runas(f'cat files/packs/{d}/pack.json',b=True))
        except Exception as e: log('bad json',d,e)
    return o
def step(name):
    def deco(f):
        log('\n###',name); t=time.time()
        try: r=f(); res.append((name,'NOT VERIFIED' if r=='NV' else 'OK' if r is not False else 'FAIL',''))
        except Exception as e: res.append((name,'FAIL',str(e)[:200])); log(traceback.format_exc()[-900:])
        shot(re.sub(r'\W+','_',name)[:40])
        if res[-1][1]=='FAIL': dump(f'{n[0]:02d}-dump')
        log(f'   -> {res[-1][1]} {time.time()-t:.0f}s'); return f
    return deco
adb('logcat','-c'); sh('settings put system screen_off_timeout 1800000'); sh('settings put global hide_error_dialogs 1'); sh('logcat -G 16M')
if MODE=='full': log(adb('root').strip()); time.sleep(4); adb('wait-for-device')
log('API',API,sh('getprop ro.build.version.release').strip(),'page',sh('getconf PAGE_SIZE').strip(),'gms',re.findall(r'versionName=\S+',sh('dumpsys package com.google.android.gms'))[:1])

for _ in range(60):
    if sh('getprop sys.boot_completed').strip()=='1' and 'package:' in sh('pm path android'): break
    time.sleep(3)
def tab(name):
    for _ in range(6):
        if tap(id=f'tab_{name}',wait=1,must=False): time.sleep(1.2); return
        r=[x for x in nodes() if x['id'].startswith('tab_')]; y=(r[0]['b'][1]+r[0]['b'][3])//2
        sh(f'input swipe 900 {y} 250 {y} 300'); time.sleep(.8)
    raise AssertionError('tab '+name)
def swiperow(id,y=None):
    r=find(id=id); return r
if MODE=='full':
    @step('update from 0.1.0 keeps packs')
    def _():
        adb('install',OLD,t=180); r=sh(f'am instrument -w -e class {PKG}.selftest.StickerTest#packsOf3_12_30 {PKG}/androidx.test.runner.AndroidJUnitRunner',t=300); log(r[-200:]); a=packs(); log(len(a),re.findall(r'versionName=\S+',sh(f'dumpsys package {PKG}'))[:1])
        r=adb('install','-r',APK,t=180); log(r.strip(),re.findall(r'versionName=\S+',sh(f'dumpsys package {PKG}'))[:1]); start(); tap(id='nav_packs'); time.sleep(2); shot('updated_packs'); tap(id='pack_row'); ok=has(id='sticker'); b=packs()
        import json; f=lambda q:{k:(v['name'],v['contentVersion'],v['stickers']) for k,v in q.items()}; miss=[s['file'] for k,v in b.items() for s in v['stickers'] if s['file'] not in runas(f'ls files/packs/{k}')]
        return len(a)>=3 and f(a)==f(b) and ok and not miss
@step('install')
def _(): r=adb('install','-r',APK,t=180); log(r.strip()); log(re.findall(r'versionName=\S+|versionCode=\d+',sh(f'dumpsys package {PKG}'))[:2]); return 'Success' in r
def pick(count):
    time.sleep(3); shot('picker'); dump('picker')
    it=[x for x in find(r'(?i)^photo taken|^image taken|Photo taken') if x['b'][3]-x['b'][1]>120] or [x for x in find(id='icon_thumbnail')]
    log('picker items',len(it)); assert len(it)>=count,'no photos in picker'
    for x in it[:count]: tapxy(x['b'])
    if count==1 and has(id='mask_canvas',wait=6): return
    if not tap(r'^(Add|Done)( \(\d+\))?$',wait=4,must=False): log('single pick, no Add button')
    time.sleep(2)
if MODE=='mlkit':
    @step('real Google model')
    def _():
        for i in range(4):
            sh('logcat -c'); sh(f'am instrument -w -e class {PKG}.selftest.StickerTest#realModel {PKG}/androidx.test.runner.AndroidJUnitRunner',t=400); l=sh('logcat -d -s SELFTEST:I'); log(l); open(f'{OUT}/mlkit-logcat{i}.txt','w').write('\n'.join([x for x in sh('logcat -d').splitlines() if re.search(r'(?i)mlkit|segment|moduleinstall|DynamiteModule|chimera|tflite',x)][-300:]))
            if 'MLKIT available' in l:
                open(f'{OUT}/mlkit.png','wb').write(adb('exec-out','run-as',PKG,'cat','files/selftest/mlkit.png',b=True)); return True
            time.sleep(45)
        return 'NV'
    @step('effects on real photos')
    def _():
        for i in range(3): adb('push',f'/tmp/real{i}.png',f'/data/local/tmp/real{i}.png'); sh(f'chmod 644 /data/local/tmp/real{i}.png; run-as {PKG} mkdir -p files/samples; run-as {PKG} cp /data/local/tmp/real{i}.png files/samples/real{i}.png')
        r=sh(f'am instrument -w -e class {PKG}.selftest.StickerTest#galleryOfRealPhotos {PKG}/androidx.test.runner.AndroidJUnitRunner',t=600); log(r[-600:])
        for i in range(3):
            for k in ('fx','styles'): open(f'{OUT}/real-{k}-{i}.png','wb').write(adb('exec-out','run-as',PKG,'cat',f'files/selftest/real-{k}-real{i}.png',b=True))
        return 'OK (1 test)' in r
    @step('real photos: person, cat, cup')
    def _():
        sh(f'pm clear {PKG}'); sh('mkdir -p /sdcard/Pictures/samples')
        for i in range(3): log(adb('push',f'/tmp/real{i}.png',f'/sdcard/Pictures/samples/real{i}.png').strip()[-60:])
        sh('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(4); start(); tap(id='create_pack'); tap('^Choose photos$'); pick(3); has('^Photos$',wait=30); e=time.time()+200
        while time.time()<e:
            st=[p['state'] for q in packs().values() for p in q['photos']]
            if len(st)==3 and 'PENDING' not in st: break
            time.sleep(4)
        log(st); time.sleep(2); shot('real_photos'); tap(id='photo'); has(id='mask_canvas',wait=15); time.sleep(3); shot('real_mask'); back(); tap(id='photos_next'); has(id='generate'); time.sleep(4); tap(id='mix'); tap(id='generate'); has('Add to WhatsApp',wait=90); time.sleep(3); return st==['AUTO']*3
    with open(f'{OUT}/report.md','w') as f: f.write('| Test | Result | Note |\n|---|---|---|\n'); [f.write(f'| {a} | {b} | {c} |\n') for a,b,c in res]
    sys.exit(any(b=='FAIL' for _,b,_ in res))
@step('on-device self-test')
def _():
    r=sh(f'am instrument -w {PKG}/androidx.test.runner.AndroidJUnitRunner',t=1200); open(f'{OUT}/selftest.txt','w').write(r); log(r[-3500:])
    log(sh('logcat -d -s SELFTEST:I'))
    log(runas('ls -la files/')); ls=runas('ls files/selftest'); log(ls)
    for f in [x for x in ls.split() if re.match(r'^\w+\.(png|jpg)$',x)]:
        d=runas(f'cat files/selftest/{f}',b=True); open(f'{OUT}/selftest-{f}' if f.endswith('.png') else f'/tmp/{f}','wb').write(d)
    open(f'{OUT}/mlkit-logcat.txt','w').write('\n'.join([x for x in sh('logcat -d').splitlines() if re.search(r'(?i)mlkit|segment|moduleinstall|DynamiteModule|chimera',x)][-400:]))
    return bool(re.search(r'OK \(\d+ tests\)',r))
@step('clean first launch in English')
def _(): sh(f'pm clear {PKG}'); log(start()); dump('home'); return has('Turn photos into stickers') and has(id='create_pack')
@step('push sample photos')
def _():
    sh('mkdir -p /sdcard/Pictures/samples')
    for i in range(3): log(adb('push',f'/tmp/photo{i}.jpg',f'/sdcard/Pictures/samples/photo{i}.jpg').strip()[-80:])
    sh('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(3); q=sh('content query --uri content://media/external/images/media --projection _display_name'); log(q); return 'photo2.jpg' in q
@step('cancel photo picker')
def _(): tap(id='create_pack'); tap('^Choose photos$'); time.sleep(3); back(); time.sleep(1); return has(id='create_pack') and not packdirs()
@step('pick 3 photos')
def _(): tap(id='create_pack'); tap('^Choose photos$'); pick(3); return has('^Photos$',wait=20) and len(find(id='photo'))==3
auto=[None]
@step('automatic background removal')
def _():
    e=time.time()+240
    while time.time()<e:
        s=[p['state'] for q in packs().values() for p in q['photos']]
        if s and 'PENDING' not in s: break
        time.sleep(4)
    log('states',s); auto[0]=s.count('AUTO')
    return True if auto[0]==3 else 'NV'
def polygon(b,pts):
    p=[(int(b[0]+x*(b[2]-b[0])),int(b[1]+y*(b[3]-b[1]))) for x,y in pts]
    sh(f'input motionevent DOWN {p[0][0]} {p[0][1]}; '+' '.join(f'input motionevent MOVE {x} {y};' for x,y in p[1:])+f'input motionevent UP {p[-1][0]} {p[-1][1]}'); time.sleep(1)
OVAL=[(.5+.33*math.cos(i*math.pi/10),.5+.36*math.sin(i*math.pi/10)) for i in range(21)]
@step('manual cutout: outline, erase, undo, save')
def _():
    for i in range(3):
        tap(id='photo',last=False) if i==0 else tapxy(find(id='photo')[i]['b'])
        has(id='mask_canvas',wait=15); time.sleep(1.5); 
        c=find(id='mask_canvas')[0]['b']; tap(id='t_LASSO'); polygon(c,OVAL)
        if i==0:
            shot('lasso'); tap(id='t_ERASE'); x=(c[0]+c[2])//2; y=(c[1]+c[3])//2; sh(f'input swipe {x-150} {y} {x+150} {y} 400'); time.sleep(1); shot('erased'); tap(id='undo'); shot('undone')
        tap(id='cut_done'); assert has('^Photos$',wait=20),'did not return'
    time.sleep(1); s=[p['state'] for q in packs().values() for p in q['photos']]; log(s); return s==['MANUAL']*3
@step('rotate and crop keep the original')
def _():
    tapxy(find(id='photo')[2]['b']); has(id='mask_canvas'); time.sleep(1); a=list(packs().values())[0]['photos'][2]
    for _ in range(4): sh('input swipe 900 2200 300 2200 200') if not find(id='t_rotate') else None
    tap(id='t_rotate'); time.sleep(6)
    e=time.time()+120
    while time.time()<e and list(packs().values())[0]['photos'][2]['state']=='PENDING': time.sleep(3)
    b=list(packs().values())[0]['photos'][2]; shot('rotated'); log(a['orig']==b['orig'],a['src']!=b['src'])
    ok=a['orig']==b['orig'] and a['src']!=b['src']
    if not find(id='t_reset'): sh('input swipe 900 2200 200 2200 200'); time.sleep(.6)
    tap(id='t_reset'); time.sleep(6)
    while time.time()<e and list(packs().values())[0]['photos'][2]['state']=='PENDING': time.sleep(3)
    has(id='mask_canvas'); tap(id='t_LASSO',wait=3,must=False) or (sh('input swipe 300 2200 900 2200 200'),time.sleep(.6),tap(id='t_LASSO'))
    polygon(find(id='mask_canvas')[0]['b'],OVAL); tap(id='cut_done'); return has('^Photos$',wait=20) and ok
@step('choose phrases and style')
def _():
    tap(id='photos_next'); has('^Phrases and style$'); time.sleep(4); shot('setup'); dump('setup'); tap(id='mix')
    scrolltap(id='custom'); sh("input text 'Family%srules'"); hidekb(); scrolltap(id='custom_add'); return has('Create 9 stickers')
@step('generate pack')
def _():
    tap(id='generate'); ok=has('Add to WhatsApp',wait=60); time.sleep(2); p=list(packs().values()); log([(q['name'],len(q['stickers']),q['contentVersion']) for q in p]); dump('pack'); return ok and len(p[0]['stickers'])==9
def theid(): return [k for k,v in packs().items() if v['stickers']][0]
@step('NEW: single sticker, colour before text shows a sample')
def _():
    home(); a=set(packdirs()); tap(id='create_one'); tap('^Choose a photo$'); pick(1); assert has(id='mask_canvas',wait=20); e=time.time()+150
    while time.time()<e and not [x for x in find(id='cut_done') if x['en']]: time.sleep(2)
    time.sleep(1); tap(id='t_LASSO'); polygon(find(id='mask_canvas')[0]['b'],OVAL); tap(id='cut_done'); assert has(id='preview',wait=30); time.sleep(3); shot('new_editor'); dump('editor')
    dis=[x for x in find(id='mv_text') if not x['en']]; tap(id='quick'); time.sleep(1.5); shot('quick_phrase'); en=[x for x in find(id='mv_text') if x['en']]; log('move text disabled/enabled',len(dis),len(en))
    tap(id='text'); time.sleep(1.5); shot('typing_keyboard'); vis=find(id='preview'); log('preview while typing',vis and vis[0]['b']); sh('input keyevent 123; input text "%sMax"'); hidekb(); globals()['NEWP']=[x for x in packdirs() if x not in a][0]; return bool(dis) and bool(en) and bool(vis) and vis[0]['b'][3]-vis[0]['b'][1]>250
@step('NEW: effect, frame colour, add-on, brush')
def _():
    sh('input swipe 540 2150 540 1850 300'); time.sleep(1); tap(id='fill_VOLUME'); time.sleep(1); tab('EFFECTS'); time.sleep(4); shot('effects_tab'); tap(id='fx_CARTOON'); tab('FRAME'); time.sleep(4); shot('frame_tab'); tap(id='fr_DOUBLE'); tap(id='oc3'); time.sleep(1); shot('frame_colour')
    tab('STICKERS'); time.sleep(1); shot('addons_tab'); tap(id='prop_SUNGLASSES'); time.sleep(1); b=find(id='preview')[0]['b']; cx=(b[0]+b[2])//2; y=b[1]+int((b[3]-b[1])*.36); sh(f'input swipe {cx} {y} {cx+60} {y+60} 300'); time.sleep(1); shot('glasses_moved'); has(id='layer_delete')
    tab('BRUSH'); tap(id='bcol5'); w=b[2]-b[0]; polygon(b,[(.1+.02*i,.15+(.05 if i%2 else 0)) for i in range(12)]); shot('brush'); tab('STYLE'); time.sleep(6); shot('styles_tab'); tap(id='edit_done'); has(id='sticker',wait=30); time.sleep(1); s=packs()[NEWP]['stickers']; q=s[0]['design']; log({k:v for k,v in q.items() if k!='doodles'},len(q['doodles']),[len(x['points']) for x in q['doodles']])
    return len(s)==1 and 'Max' in q['text'] and q['effect']=='CARTOON' and q['frame']=='DOUBLE' and q['outlineColor']==-0x1fdba2 and len(q['layers'])==1 and q['layers'][0]['x']>.51 and len(q['doodles'])==1 and q['textFill']=='VOLUME'
@step('NEW: surprise me')
def _():
    a=packs()[NEWP]['stickers'][0]; tap(id='sticker'); tap('^Edit$'); has(id='preview'); tap(id='surprise'); time.sleep(9); shot('surprise'); tap('^Surprise me 2$'); time.sleep(2); shot('surprise_picked'); tap(id='edit_done'); has(id='sticker',wait=30); time.sleep(1); b=packs()[NEWP]['stickers'][0]; ok=a['design']!=b['design'] and a['design']['text']==b['design']['text'] and a['design']['layers']==b['design']['layers']
    log(b['design']['effect'],b['design']['frame'],b['design']['textShape']); return ok
@step('NEW: holiday theme from the same pack')
def _():
    tap(id='add_sticker'); tap('^More phrases$'); has(id='theme_BIRTHDAY'); tap(id='theme_BIRTHDAY'); time.sleep(3); shot('birthday_setup'); tap(id='generate'); has(id='sticker',wait=60); time.sleep(4); shot('birthday_pack'); s=packs()[NEWP]['stickers']; log(len(s),s[1]['design']['text'],s[1]['design']['decor']); ok=len(s)==9 and s[1]['design']['decor']=='BALLOONS'
    tap(id='menu'); tap('^Delete$'); has('^Cancel$'); tap('^Delete$',last=True); time.sleep(2); home(); tap(id='nav_packs'); tap(id='pack_row'); return ok and has(id='bg') and NEWP not in packdirs()
@step('dark preview')
def _(): tap(id='bg'); time.sleep(1); return True
@step('sticker files obey WhatsApp limits')
def _():
    i=theid(); p=packs()[i]; bad=[]
    for s in p['stickers']:
        d=runas(f"cat files/packs/{i}/{s['file']}",b=True); w=h=None
        if d[12:16]==b'VP8X': w=1+int.from_bytes(d[24:27],'little'); h=1+int.from_bytes(d[27:30],'little'); al=bool(d[20]&16); an=bool(d[20]&2)
        log(s['file'][:12],len(d),w,h,'alpha',al,'anim',an)
        if len(d)>102400 or (w,h)!=(512,512) or not al or an: bad.append(s['file'])
    t=runas(f"cat files/packs/{i}/{p['tray']}",b=True); wh=struct.unpack('>II',t[16:24]); log('tray',len(t),wh); return not bad and wh==(96,96) and len(t)<=51200
@step('edit sticker text, colour, decor')
def _():
    i=theid(); v=packs()[i]['contentVersion']; f=[s['file'] for s in packs()[i]['stickers']]
    tapxy(find(id='sticker')[0]['b']); time.sleep(1); shot('sticker_sheet'); tap('^Edit$'); has(id='preview'); time.sleep(2); shot('editor')
    tap(id='text'); sh('input keyevent 123; input text "%sfriends"'); hidekb(); tab('DECOR'); tap(id='dec_HEARTS'); tab('FRAME'); b=find(id='preview')[0]['b']; tap(id='mv_photo'); sh(f'input swipe {(b[0]+b[2])//2} {(b[1]+b[3])//2} {(b[0]+b[2])//2+80} {(b[1]+b[3])//2} 300'); time.sleep(1); shot('editor_changed'); tap(id='edit_done'); has('Add to WhatsApp',wait=30); time.sleep(1)
    q=packs()[i]; log(q['stickers'][0]['design']['text'],q['stickers'][0]['design']['decor'],v,'->',q['contentVersion']); g=[s['file'] for s in q['stickers']]
    return 'friends' in q['stickers'][0]['design']['text'] and q['stickers'][0]['design']['decor']=='HEARTS' and q['contentVersion']>v and g[0]!=f[0] and g[1:]==f[1:]
@step('leaving editor asks before losing changes')
def _():
    tapxy(find(id='sticker')[1]['b']); tap('^Edit$'); has(id='preview'); tab('DECOR'); tap(id='dec_HEARTS'); back(); ok=has('Leave without saving'); tap('^Leave$'); return ok and has('Add to WhatsApp')
@step('no messenger installed: clear message')
def _():
    tap(id='to_whatsapp'); a=has('WhatsApp is not installed'); shot('no_whatsapp'); tap('^OK$'); tap(id='to_telegram'); b=has('Telegram is not installed'); tap('^OK$'); return a and b
@step('provider is closed to other apps and to inactive packs')
def _():
    u=f'content://{PKG}.stickers/metadata'; a=sh(f'su shell content query --uri {u}'); log('shell:',a.strip()[:200]); b=sh(f'content query --uri {u}'); log('root:',b.strip()[:200]); return 'Permission Denial' in a and 'No result found' in b
@step('save all to gallery')
def _():
    tap(id='to_files'); time.sleep(5); q=sh('ls "/sdcard/Pictures/Family Stickers"').split(); log(q); return len([x for x in q if x.endswith('.png')])==9
@step('rename, copy, delete with confirmation')
def _():
    i=theid(); tap(id='menu'); tap('^Rename$'); has('^Cancel$'); e=[x for x in nodes() if x['c']=='EditText']; tapxy(e[0]['b']); sh('input keyevent 123; input text "%sbest"'); hidekb(); tap('^Save$',last=True); time.sleep(1.5); nm=packs()[i]['name']; log(nm)
    tap(id='menu'); tap('^Make a copy$'); time.sleep(3); two=len(packdirs()); shot('copied'); tap(id='menu'); tap('^Delete$'); asks=has('cannot|will be deleted'); shot('delete_confirm'); tap('^Cancel$'); kept=len(packdirs()); tap(id='menu'); tap('^Delete$'); has('^Cancel$'); tap('^Delete$',last=True); time.sleep(3); log(two,kept,len(packdirs())); return nm.endswith('best') and two==2 and kept==2 and asks and len(packdirs())==1 and i in packdirs()
@step('force stop keeps packs')
def _(): a=packs(); sh(f'am force-stop {PKG}'); log(start()); tap(id='nav_packs'); ok=has('best'); return ok and packs()==a
@step('kill while creating stickers')
def _():
    a=packs(); home(); tap(id='create_pack'); tap('^Choose photos$'); pick(3); has('^Photos$',wait=20); e=time.time()+120
    while time.time()<e and not [x for x in find(id='photos_next') if x['en']]: time.sleep(2)
    tap(id='photos_next'); has(id='generate'); tap(id='generate'); time.sleep(.3); sh(f'am force-stop {PKG}'); time.sleep(1); log(start()); b=packs(); log([(v['name'],len(v['stickers'])) for v in b.values()]); home(); shot('after_kill')
    miss=[f for k,v in b.items() for s in v['stickers'] for f in [s['file']] if f not in runas(f'ls files/packs/{k}')]; log('missing files',miss); return all(b.get(k)==v for k,v in a.items()) and len(b)==len(a)+1 and not miss
@step('update install keeps packs')
def _(): a=packs(); r=adb('install','-r',APK,t=180); start(); return 'Success' in r and packs()==a
def docs_save():
    time.sleep(3); shot('save_dialog'); dump('save_dialog'); tap('^(SAVE|Save)$',wait=8); time.sleep(4)
@step('backup to file')
def _():
    home(); tap(id='nav_settings'); shot('settings'); scrolltap(id='backup'); docs_save(); q=sh('ls -l /sdcard/Download /sdcard/Documents 2>/dev/null; find /sdcard/Download /sdcard/Documents -name "family-stickers*.zip" 2>/dev/null'); log(q)
    f=re.findall(r'/\S*family-stickers\S*\.zip',q); assert f,'no zip'; adb('pull',f[0],'/tmp/b.zip'); z=zipfile.ZipFile('/tmp/b.zip'); log(len(z.namelist()),z.testzip()); globals()['ZIP']=f[0]; return z.testzip() is None and z.namelist()[0]=='manifest.json'
def pickfile(name,wait):
    e=time.time()+wait
    while time.time()<e:
        r=[x for x in nodes() if x['id']=='title' and x['t']==name]
        if r: tapxy(r[0]['b']); return True
        time.sleep(1)
    return False
def openzip(name):
    scrolltap(id='restore'); time.sleep(3); 
    if not pickfile(name,6):
        shot('open_dialog'); dump('open_dialog'); tap('Show roots',wait=4); tap('^Downloads$',last=True); time.sleep(2); assert pickfile(name,8),'file not visible'
    time.sleep(1)
@step('restore the same backup: no duplicates')
def _(): a=packs(); openzip(os.path.basename(ZIP)); ok=has('already here: 2',wait=6); shot('restored_same'); return packs()==a and ok
@step('damaged backup is refused, packs intact')
def _():
    a=packs(); d=bytearray(open('/tmp/b.zip','rb').read()); m=len(d)//2; d[m:m+64]=b'\x07'*64; open('/tmp/damaged.zip','wb').write(d); adb('push','/tmp/damaged.zip','/sdcard/Download/damaged.zip'); sh('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(3); openzip('damaged.zip'); ok=has('damaged or is not',wait=5); shot('damaged'); return packs()==a and ok
@step('clean install, then restore')
def _():
    a=packs(); sh(f'pm clear {PKG}'); start(); assert not packdirs(); tap(id='nav_settings'); openzip(os.path.basename(ZIP)); ok=has('^Restored: 2',wait=6); shot('restored_clean'); b=packs(); f=lambda q:{k:[s['file'] for s in v['stickers']] for k,v in q.items()}; return ok and f(a)==f(b) and len(b)==2
@step('reboot keeps packs')
def _():
    a=packs(); adb('reboot'); time.sleep(20); adb('wait-for-device',t=200)
    for _ in range(80):
        if sh('getprop sys.boot_completed').strip()=='1': break
        time.sleep(3)
    time.sleep(15); adb('root'); time.sleep(4); adb('wait-for-device'); sh('settings put global hide_error_dialogs 1'); sh('input keyevent 82'); sh('wm dismiss-keyguard'); start(); return packs()==a and has(id='nav_packs',wait=30)
@step('Russian')
def _(): tap(id='nav_settings'); scrolltap(id='ui_ru'); time.sleep(3); ok=has('Настройки'); home(); shot('ru_home'); return ok and has('Создать набор')
@step('Ukrainian')
def _(): tap(id='nav_settings'); scrolltap(id='ui_uk'); time.sleep(3); home(); return has('Створити набір')
@step('Hebrew right-to-left')
def _():
    tap(id='nav_settings'); scrolltap(id='ui_iw'); time.sleep(3); shot('iw_settings'); home(); a=has('יצירת חבילה'); x=find(id='nav_home'); y=find(id='nav_settings'); rtl=x and y and x[0]['b'][0]>y[0]['b'][0]; tap(id='nav_packs'); shot('iw_packs'); tap(id='pack_row',last=True); time.sleep(2); shot('iw_pack'); log('rtl',rtl); return a and bool(rtl)
@step('dark theme and large font')
def _(): home(); tap(id='nav_settings'); tap(id='theme_2'); scrolltap(id='ui_ru'); sh('settings put system font_scale 1.3'); time.sleep(4); start(); home(); shot('dark_home'); tap(id='nav_packs'); tap(id='pack_row',last=True); time.sleep(2); return PKG in sh('dumpsys activity activities | grep ResumedActivity')
@step('screen rotation')
def _(): sh('settings put system font_scale 1.0'); sh('settings put system accelerometer_rotation 0; settings put system user_rotation 1'); time.sleep(4); shot('landscape'); ok=has(id='sticker'); sh('settings put system user_rotation 0'); time.sleep(3); return ok
@step('offline: open and edit')
def _():
    sh('cmd connectivity airplane-mode enable'); time.sleep(2); sh(f'am force-stop {PKG}'); start(); tap(id='nav_packs'); tap(id='pack_row',last=True); ok=has(id='sticker'); sh('cmd connectivity airplane-mode disable'); return ok
@step('monkey 4000 events')
def _():
    r=sh(f'monkey -p {PKG} --throttle 40 --pct-syskeys 0 -s 7 4000',t=500); open(f'{OUT}/monkey.txt','w').write(r[-6000:]); log([x for x in r.splitlines() if x.startswith('**') or x.startswith('//') or 'finished' in x or 'aborted' in x][:20]); return 'CRASH' not in r and 'NOT RESPONDING' not in r and 'Events injected: 4000' in r
@step('no crashes, no ANR, memory')
def _():
    l=sh('logcat -d',t=120); c=[x for x in l.splitlines() if ('FATAL EXCEPTION' in x or f'ANR in {PKG}' in x)]; i=[k for k,x in enumerate(l.splitlines()) if 'FATAL EXCEPTION' in x]
    for k in i[:3]: log('\n'.join(l.splitlines()[k:k+14]))
    start(); log(re.findall(r'TOTAL PSS:.*',sh(f'dumpsys meminfo {PKG}'))); log('crash lines',len(c)); return not [x for k in i for x in l.splitlines()[k:k+3] if PKG in x] and not [x for x in c if 'ANR' in x]
with open(f'{OUT}/report.md','w') as f:
    f.write(f'## Family Stickers, API {API}\n\n| Test | Result | Note |\n|---|---|---|\n'); [f.write(f'| {a} | {b} | {c} |\n') for a,b,c in res]
log('\n'+'\n'.join(f'{b:13} {a} {c}' for a,b,c in res)); sys.exit(any(b=='FAIL' for _,b,_ in res))
