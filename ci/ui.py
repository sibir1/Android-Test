"""Fresh English Android 14 emulator only. Run from project root."""
import re, subprocess, time, traceback, os
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = 'com.denisairtech.pdfreader'
PKG = BASE + '.debug'
OUT = Path('results')
lines = []
def adb(*args, data=None):
    return subprocess.run(['adb', *map(str,args)], check=True, input=data,
                          stdout=subprocess.PIPE, timeout=60).stdout
def shell(*args):
    return adb('shell', *args)
def capture(label):
    png = adb('exec-out','screencap','-p')
    if not png.startswith(b'\x89PNG'):
        raise RuntimeError('Screenshot failed')
    (OUT / (label+'.png')).write_bytes(png)
def find(key, value=None):
    end = time.monotonic()+24
    while time.monotonic()<end:
        shell('rm','-f','/sdcard/ui.xml')
        shell('uiautomator','dump','/sdcard/ui.xml')
        try:
            raw = adb('exec-out','cat','/sdcard/ui.xml')
            tree = ET.fromstring(raw)
        except (ET.ParseError,subprocess.CalledProcessError):
            continue
        (OUT/'last.xml').write_bytes(raw)
        for n in tree.iter('node'):
            if n.get('package') != PKG: continue
            rid = n.get('resource-id','').split('/')[-1]
            labels = [n.get(k,'').strip().casefold() for k in ('text','content-desc')]
            if key and rid != key: continue
            if value and value.casefold() not in labels: continue
            if n.get('enabled') == 'true': return n
    if (OUT/'last.xml').exists() and os.getenv('SUITE')=='pdf':
        print([(n.get('resource-id','').split('/')[-1],n.get('text','')[:60],n.get('content-desc','')[:60]) for n in ET.parse(OUT/'last.xml').iter('node') if n.get('package')==PKG][:60],flush=True)
    raise AssertionError((key,value))
def tap(key='', value=None):
    node = find(key,value)
    x,y,r,b = map(int,re.findall(r'-?\d+',node.get('bounds')))
    if r<=x or b<=y: raise AssertionError('Empty bounds')
    shell('input','tap',(x+r)//2,(y+b)//2)
    time.sleep(.45)
def check(label,key,value=None):
    find(key,value)
    capture(label)
    (OUT/(label+'.xml')).write_bytes((OUT/'last.xml').read_bytes())
    lines.append('- OK '+label)
    print(lines[-1],flush=True)
def test():
    adb('install','-t','app.apk')
    adb('logcat','-c')
    shell('am','start','-W','-n',PKG+'/'+BASE+'.ui.HomeActivity')
    check('01-recent','emptyTitle','No recent files')
    for num,tab,title in [('02','Favorites','No favorites yet'),('03','Folder','Choose a folder with PDFs'),('04','Recent','No recent files')]:
        tap(value=tab)
        check(num+'-'+tab,'emptyTitle',title)
    tap('action_night')
    check('05-night','action_night','Day mode')
    tap('action_night')
    check('06-day','action_night','Night mode')
    path='files/inbox/ci/demo.pdf'
    shell('run-as',PKG,'mkdir','-p','files/inbox/ci')
    pdf=Path('ci/demo.pdf').read_bytes()
    adb('shell','-T','run-as',PKG,'tee',path,data=pdf)
    if adb('exec-out','run-as',PKG,'cat',path)!=pdf: raise IOError('PDF copy failed')
    shell('am','start','-W','-n',PKG+'/'+BASE+'.ui.ViewerActivity','-a','android.intent.action.VIEW',
          '-d','file:///data/user/0/'+PKG+'/'+path,'-t','application/pdf')
    check('07-open','pageCounter','1 / 3')
    tap('pageCounter')
    find('input')
    shell('input','keyevent','KEYCODE_MOVE_END','KEYCODE_DEL','KEYCODE_3')
    find('input','3')
    tap('button1')
    check('08-page','pageCounter','3 / 3')
    tap('action_search')
    find('searchInput')
    shell('input','text','needle')
    shell('input','keyevent','KEYCODE_ENTER')
    check('09-search','searchLabel','1 / 1')
    tap('searchClose')
    check('10-hit','pageCounter','2 / 3')
    for num,expected in [('11','Page 2'),('12','No bookmarks in this document')]:
        tap('action_toggle_bookmark')
        time.sleep(2)
        tap('navPages')
        tap(value='Bookmarks')
        check(num+'-bookmarks','',expected)
        shell('input','keyevent','KEYCODE_BACK')
        find('pageCounter')
    tap('navView')
    check('13-themes','themeSepia')
    shell('input','keyevent','KEYCODE_BACK')
    tap('navMarks')
    check('14-tools','toolPen')
    time.sleep(3)
    tap('toolsDone')
    check('15-reader','pageCounter','2 / 3')
def main():
    OUT.mkdir(exist_ok=True)
    try:
        test()
    except Exception:
        lines.append('- FAIL\n'+traceback.format_exc())
        try: capture('failure')
        except Exception: traceback.print_exc()
        raise
    finally:
        try:
            log=adb('logcat','-d','-t','3000').decode(errors='replace')
            (OUT/'logcat.txt').write_text(log)
            if re.search(r'(Process: |ANR in |>>> )'+re.escape(PKG)+r'\b',log):
                lines.append('- FAIL crash or ANR')
        finally:
            report='\n'.join(lines)+'\n'
            (OUT/'report.md').write_text(report)
            if os.getenv('GITHUB_STEP_SUMMARY'):
                with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f: f.write(report)
    if any(line.startswith('- FAIL') for line in lines): raise RuntimeError('See report')
if __name__=='__main__': main()
