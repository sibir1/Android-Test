from pathlib import Path
import os, json, re, time, traceback, struct, shlex
from ui import adb,shell,find,tap,capture,PKG,BASE,OUT,lines
import ui
path='files/inbox/ci/demo.pdf'
def snap(label):
    time.sleep(.45)
    capture(label)
    lines.append('- OK '+label)
    print(lines[-1],flush=True)
def check(label,k='',v=None):
    find(k,v)
    snap(label)
def back():
    shell('input','keyevent','KEYCODE_BACK')
    time.sleep(.6)
def stop():
    shell('am','force-stop',PKG)
def home():
    stop()
    shell('am','start','-W','-n',PKG+'/'+BASE+'.ui.HomeActivity')
def viewer():
    stop()
    shell('am','start','-W','-n',PKG+'/'+BASE+'.ui.ViewerActivity','-a','android.intent.action.VIEW','-d','file:///data/user/0/'+PKG+'/'+path,'-t','application/pdf')
    find('pageCounter')
def files(folder):
    return shell('run-as',PKG,'find',folder,'-type','f').decode().splitlines()
def read(p):
    return adb('shell','-T','run-as',PKG,'cat',shlex.quote(p))
def marks():
    return [m for p in files('files/marks') if p.endswith('.json') for m in json.loads(read(p))]
def verify(label,kind,text=None,present=True):
    for _ in range(8):
        time.sleep(.5)
        data=marks()
        if any(m['type']==kind and (text==None or m['text']==text) for m in data)==present:
            snap(label)
            return
    raise AssertionError((kind,text,present,[(m['type'],m['text']) for m in data]))
def result(label):
    find('', 'The new file is ready')
    import io, tarfile
    suffix={'61-protected':'protected','65-unprotected':'no password','29-marked':'with marks','57-rotated':'rotated','58-extracted':'pages','59-deleted':'edited'}[label]
    paths=[p for p in files('cache/share') if p.endswith(suffix+'.pdf')]
    assert paths,files('cache/share')
    try:
        b=read(paths[-1])
        assert b.startswith(b'%PDF')
    except Exception:
        raw=adb('exec-out','run-as',PKG,'tar','-cf','-','cache/share')
        with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
            b=tar.extractfile(paths[-1]).read()
    assert b.startswith(b'%PDF'),b[:40]
    (OUT/(label+'-'+suffix+'.pdf')).write_bytes(b)
    snap(label)
    tap('button3')
def word(s):
    shell('input','text',s)
def more(s):
    tap('navMore')
    tap(value=s)
def stroke(x,y,x2,y2):
    shell('input','swipe',x,y,x2,y2,550)
def size():
    capture('viewport')
    return struct.unpack('>II',(OUT/'viewport.png').read_bytes()[16:24])
def at(x,y):
    w,h=size()
    shell('input','tap',int(w*x),int(h*y))
def enter(s):
    find('input')
    word(s)
    tap('button1')
def pen():
    viewer()
    tap('navMarks')
    w,h=size()
    stroke(w//4,h//3,3*w//4,h//2)
    verify('16-ink','INK')
    tap('toolUndo')
    verify('17-undo','INK',present=False)
    stroke(w//4,h//3,3*w//4,h//2)
    find('toolUndo')
    tap('toolEraser')
    stroke(w//2,h//3,w//2,h//2)
    verify('18-eraser','INK',present=False)
def notes():
    viewer()
    tap('navMarks')
    tap('toolNote')
    at(.35,.32)
    enter('NoteOne')
    find('markEdit')
    verify('19-note','NOTE','NoteOne')
    tap('markEdit')
    find('input')
    shell('input','keyevent','KEYCODE_MOVE_END')
    enter('Two')
    verify('20-edited','NOTE','NoteOneTwo')
    tap('markDelete')
    verify('21-remove-note','NOTE',present=False)
def textmark():
    viewer()
    tap('navMarks')
    tap('toolText')
    at(.4,.4)
    enter('Text223')
    verify('22-text','TEXT','Text223')
    viewer()
    verify('23-text-reopened','TEXT','Text223')
def signature():
    viewer()
    tap('navMarks')
    tap('toolSignature')
    x,y,r,b=map(int,re.findall(r'\d+',find('pad').get('bounds')))
    def draw():
        stroke(x+60,y+60,(x+r)//2,b-60)
        stroke((x+r)//2,b-60,r-60,y+60)
    draw()
    snap('24-pad')
    tap('button3')
    tap('button1')
    check('25-clear-pad','pad')
    draw()
    tap('button1')
    find('toolSignature')
    at(.46,.54)
    find('markDone')
    verify('26-signature','SIGNATURE')
    tap('markDone')
    viewer()
    verify('27-reopened-signature','SIGNATURE')
    tap('navPages')
    tap(value='Marks')
    check('28-list-signature','title','Signature')
    back()
def export():
    viewer()
    more('Save a copy with marks')
    result('29-marked')
def delete_sig():
    viewer()
    assert any(m['type']=='SIGNATURE' for m in marks())
    at(.46,.54)
    tap('markDelete')
    verify('30-remove-signature','SIGNATURE',present=False)
    viewer()
    verify('31-reopened-deleted','SIGNATURE',present=False)
def turn():
    viewer()
    tap('pageCounter')
    find('input')
    shell('input','keyevent','KEYCODE_MOVE_END','KEYCODE_DEL','KEYCODE_2')
    tap('button1')
    find('pageCounter','2 / 3')
    try:
        for i,label in [(1,'32-landscape'),(0,'33-portrait')]:
            shell('wm','user-rotation','lock',i)
            time.sleep(2)
            w,h=size()
            assert (w>h)==bool(i)
            check(label,'pageCounter','2 / 3')
            if i == 1:
                shell('input','swipe',w//2,int(h*.60),w//2,int(h*.30),750)
                time.sleep(1)
                capture('landscape-scrolled')
    finally:
        shell('wm','user-rotation','lock',0)
def reading():
    viewer()
    tap('navView')
    tap('openText')
    t=find('textContent').get('text')
    assert 'page 2' in t and 'needle' in t,t
    snap('34-text-pane')
    tap('textBigger')
    snap('35-larger')
    tap('textSmaller')
    tap('textNext')
    assert 'page 3' in find('textContent').get('text')
    snap('36-next')
    tap('textPrev')
    assert 'needle' in find('textContent').get('text')
    snap('37-prev')
    tap('textClose')
    check('38-closed','pageCounter','2 / 3')
def modes():
    viewer()
    tap('navView')
    for i,k in enumerate(['scrollPages','scrollPagesRtl','scrollContinuous','volumeKeys','keepScreen','lockRotation'],39):
        before=find(k).get('checked')
        tap(k)
        assert find(k).get('checked')!=before,k
        snap(str(i)+'-'+k)
    back()
    viewer()
    tap('navView')
    assert find('lockRotation').get('checked')=='true'
    snap('45-lock-saved')
    tap('lockRotation')
    tap('themeSepia')
    find('navView')
    viewer()
    tap('navView')
    assert find('themeSepia').get('checked')=='true'
    snap('46-sepia-saved')
def badpage():
    viewer()
    initial=find('pageCounter').get('text')
    tap('pageCounter')
    find('input')
    shell('input','keyevent','KEYCODE_MOVE_END','KEYCODE_DEL','KEYCODE_9')
    tap('button1')
    check('47-invalid-page','pageCounter',initial)
def favorites():
    viewer()
    more('Add to favorites')
    time.sleep(2)
    home()
    tap(value='Favorites')
    check('48-favorite','title','demo')
    tap('star')
    check('49-unstar','emptyTitle','No favorites yet')
    tap(value='Recent')
    tap('title','demo')
    check('50-recent-open','pageCounter')
def language():
    home()
    for i,(lang,menu,tab) in enumerate([('Русский','Language','Недавние'),('עברית','Язык','אחרונים'),('Українська','שפה','Недавні'),('English','Мова','Recent')],51):
        shell('input','keyevent','KEYCODE_MENU')
        tap(value=menu)
        tap(value=lang)
        find('',tab)
        home()
        check(str(i)+'-language','',tab)
def picker():
    home()
    tap('fabOpen')
    time.sleep(2)
    assert 'documentsui' in shell('dumpsys','activity','activities').decode().split('topResumedActivity=')[-1].splitlines()[0].lower()
    snap('55-picker')
    back()
    check('56-cancel','fabOpen')
def rotate():
    viewer()
    more('Rotate pages')
    tap(value='All pages, right')
    result('57-rotated')
def pages(delete):
    viewer()
    more('Delete pages' if delete else 'Save some pages separately')
    find('input')
    shell('input','keyevent','KEYCODE_MOVE_END','KEYCODE_DEL','KEYCODE_2')
    tap('button1')
    result('59-deleted' if delete else '58-extracted')
def invalid():
    viewer()
    more('Delete pages')
    find('input')
    shell('input','keyevent','KEYCODE_MOVE_END','KEYCODE_DEL')
    enter('1-3')
    check('60-all-refused','pageCounter','1 / 3')
def protected():
    viewer()
    more('Set or remove a password')
    enter('Demo225')
    result('61-protected')
    data=(OUT/'61-protected-protected.pdf').read_bytes()
    dst='files/inbox/ci/locked.pdf'
    adb('shell','-T','run-as',PKG,'tee',dst,data=data)
    stop()
    shell('am','start','-W','-n',PKG+'/'+BASE+'.ui.ViewerActivity','-a','android.intent.action.VIEW','-d','file:///data/user/0/'+PKG+'/'+dst,'-t','application/pdf')
    check('62-prompt','','This file is password protected')
    tap('button1')
    check('63-required','','Enter the password')
    enter('Demo225')
    check('64-unlocked','pageCounter','1 / 3')
    more('Set or remove a password')
    result('65-unprotected')
def external(label,app):
    time.sleep(3)
    state=shell('dumpsys','activity','activities').decode()
    top=[s for s in state.splitlines() if 'topResumedActivity=' in s]
    assert top and app in top[0].lower(),top[:1]
    snap(label)
def printing():
    viewer()
    more('Print')
    external('66-print-preview','printspooler')
    back()
    check('67-print-cancel','pageCounter')
def merge():
    home()
    tap('toolMerge')
    external('68-merge-picker','documentsui')
    back()
    check('69-merge-cancel','toolMerge')
def viewfont():
    shell('settings','put','system','font_scale','1.3')
    try:
        viewer()
        tap('navView')
        check('70-large-font','scrollPagesRtl','Right to left')
    finally:
        shell('settings','put','system','font_scale','1.0')

def test():
    adb('install','-t','app.apk')
    adb('logcat','-c')
    shell('run-as',PKG,'mkdir','-p','files/inbox/ci')
    pdf=Path('ci/demo.pdf').read_bytes()
    adb('shell','-T','run-as',PKG,'tee',path,data=pdf)
    assert read(path)==pdf
    groups={'extras':[protected,printing,merge,viewfont],'marks':[pen,notes,textmark,signature,export,delete_sig],
            'reader':[turn,reading,modes,badpage],
            'languages':[favorites,language,picker],
            'documents':[rotate,lambda:pages(False),lambda:pages(True),invalid]}
    for fn in groups[os.environ['GROUP']]:
        try:
            print('Starting',fn.__name__,flush=True)
            fn()
        except Exception:
            traceback.print_exc()
            lines.append('- FAIL '+fn.__name__+' '+traceback.format_exc().strip().splitlines()[-1])
            capture('failure-'+str(len(lines)))
    assert read(path)==pdf
    lines.append('- OK original PDF bytes unchanged')
ui.test=test
ui.main()
