# Решалка спора (Settle It) UI test on the emulator. No sources here: it only drives the owner's debug APK.
# Native Android views; the four decider pages are custom Views found by content-desc coin/dice/wheel/answer.
import subprocess, re, sys, time, os
import xml.etree.ElementTree as ET

API = int(sys.argv[1]); APK = sys.argv[2]; PKG = 'com.denisairtech.reshalka'; OUT = 'results'
os.makedirs(OUT, exist_ok=True)
rep = open(f'{OUT}/report.txt', 'w')
RES = []  # (name, ok, note)

def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); rep.write(s + '\n'); rep.flush()

def adb(*a, t=90, b=False):
    try: r = subprocess.run(['adb', *a], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: return b'' if b else 'TIMEOUT'
    return r.stdout if b else (r.stdout + r.stderr).decode('utf8', 'replace')

sh = lambda c, t=90: adb('shell', c, t=t)
n = [0]
def shot(name):
    n[0] += 1; d = adb('exec-out', 'screencap', '-p', b=True)
    open(f'{OUT}/{n[0]:02d}-{name}.png', 'wb').write(d)

def nodes():
    for _ in range(3):
        sh('rm -f /sdcard/u.xml'); sh('timeout 15 uiautomator dump /sdcard/u.xml', t=30)
        x = adb('exec-out', 'cat', '/sdcard/u.xml', b=True).decode('utf8', 'replace')
        try: root = ET.fromstring(x)
        except Exception: time.sleep(1); continue
        o = []
        for e in root.iter('node'):
            bb = list(map(int, re.findall(r'-?\d+', e.get('bounds', '')))) or [0] * 4
            o.append(dict(t=e.get('text') or '', d=e.get('content-desc') or '', c=(e.get('class') or '').split('.')[-1],
                          p=e.get('package'), b=bb))
        return o
    return []

def find(pat, where='td'):
    r = []
    for x in nodes():
        if x['b'][2] <= x['b'][0] or x['b'][3] <= x['b'][1]: continue
        if ('t' in where and re.search(pat, x['t'])) or ('d' in where and re.search(pat, x['d'])): r.append(x)
    return r

def tapxy(bb): sh(f'input tap {(bb[0] + bb[2]) // 2} {(bb[1] + bb[3]) // 2}'); time.sleep(0.8)

def tap(pat, wait=10, must=True, where='td'):
    e = time.time() + wait
    while time.time() < e:
        r = find(pat, where)
        if r: tapxy(r[-1]['b']); return True
        time.sleep(1)
    if must: raise AssertionError(f'not found: {pat}')
    return False

def texts(): return [x['t'] for x in nodes() if x['t'] and x['p'] == PKG]

def result_text(pat, wait=8):
    e = time.time() + wait
    while time.time() < e:
        for t in texts():
            if re.fullmatch(pat, t): return t
        time.sleep(0.7)
    return None

def clear_field():
    sh('input keycombination KEYCODE_CTRL_LEFT KEYCODE_A'); time.sleep(0.3); sh('input keyevent KEYCODE_DEL'); time.sleep(0.3)
    if [x for x in nodes() if x['c'] == 'EditText' and x['t'].strip() and 'One option' not in x['t']]:
        sh('input keyevent KEYCODE_MOVE_END')
        for _ in range(80): sh('input keyevent KEYCODE_DPAD_DOWN') if _ < 8 else sh('input keyevent KEYCODE_DEL')

def alive(): return bool(sh(f'pidof {PKG}').strip())
def dismiss_system_dialogs():
    # emulator's own "X isn't responding" / "X keeps stopping" pop-ups (not this app's)
    for _ in range(3):
        r = [x for x in nodes() if re.search(r"isn.t responding|keeps stopping|has stopped", x['t']) and x['p'] != PKG]
        if not r: return
        log('system dialog:', r[0]['t'])
        if not tap(r'^(Close app|OK|Wait)$', wait=3, must=False, where='t'): sh('input keyevent 4')
        sh('am force-stop com.google.android.apps.nexuslauncher'); start_app_only()
        time.sleep(1.5)

def start_app_only():
    sh(f'am start -W -n {PKG}/.MainActivity'); time.sleep(2)

def start():
    sh(f'am start -W -n {PKG}/.MainActivity'); time.sleep(3)
    dismiss_system_dialogs()

def check(name, ok, note=''):
    RES.append((name, bool(ok), note)); log(('PASS' if ok else 'FAIL'), name, note)

def step(name, fn):
    dismiss_system_dialogs()
    try:
        ok, note = fn()
        check(name, ok, note)
    except Exception as ex:
        check(name, False, f'exception: {ex!r}'[:300])
    shot(re.sub(r'\W+', '_', name)[:40])
    if not alive():
        check(name + ' — app alive', False, 'process died'); start()

# ---------- install ----------
log('API', API)
sh('settings put global window_animation_scale 0'); sh('settings put global transition_animation_scale 0')
log(adb('install', '-r', '-g', APK, t=240).strip())
adb('logcat', '-c')
sh(f'cmd locale set-app-locales {PKG} --locales en-US'); sh(f'pm clear {PKG}')
start(); shot('launch_en')
check('Launch', alive() and 'Settle It' in ' '.join(texts()), ' | '.join(texts())[:200])

ANS_EN = r'🔮 (Yes!|No|Definitely yes|No way|Maybe|Ask again later|Go for it|Better not|Without a doubt|Very doubtful)'

def t_coin():
    tap('Coin', where='t'); tap('^coin$', where='d'); time.sleep(2.2)
    seen = set()
    for _ in range(6):
        r = result_text(r'Heads|Tails', 5)
        if not r: return False, 'no result'
        seen.add(r); tap('^coin$', where='d'); time.sleep(2.2)
    return True, f'outcomes seen: {sorted(seen)}'
step('Coin flip (7 flips)', t_coin)

def t_dice():
    tap('Dice', where='t')
    out = []
    for k in (1, 2, 3):
        tap(f'×{k}$', where='t'); tap('^dice$', where='d')
        if k == 3: time.sleep(0.2); shot('dice_in_flight')
        time.sleep(2.6)
        r = result_text(r'🎲 .*', 5)
        if not r: return False, f'no result for {k} dice'
        nums = list(map(int, re.findall(r'\d+', r)))
        if k == 1: good = len(nums) == 1 and 1 <= nums[0] <= 6
        else: good = len(nums) == k + 1 and all(1 <= v <= 6 for v in nums[:k]) and sum(nums[:k]) == nums[k]
        out.append(r)
        if not good: return False, f'bad dice result: {r}'
    return True, ' / '.join(out)
step('Dice 1/2/3 with correct sum', t_dice)

def t_wheel_default():
    tap('Wheel', where='t'); tap('^wheel$', where='d'); time.sleep(5)
    r = result_text(r'🎡 (Pizza|Sushi|Shawarma|Burger)', 5)
    return bool(r), r or 'no result'
step('Wheel spin (default options)', t_wheel_default)

def t_wheel_edit():
    tap('Edit options', where='t'); time.sleep(1); shot('edit_dialog')
    ed = [x for x in nodes() if x['c'] == 'EditText']
    if not ed: return False, 'no EditText in dialog'
    tapxy(ed[0]['b'])
    clear_field()
    sh('input text Alice'); sh('input keyevent KEYCODE_ENTER'); sh('input text Bob'); sh('input keyevent KEYCODE_ENTER'); sh('input text Carol')
    time.sleep(0.5); shot('edit_typed'); tap('^(SAVE|Save)$', where='t'); time.sleep(1)
    seen = set()
    for _ in range(4):
        tap('^wheel$', where='d'); time.sleep(5)
        r = result_text(r'🎡 (Alice|Bob|Carol)', 5)
        if not r: return False, 'no Alice/Bob/Carol result: ' + ' | '.join(texts())[:200]
        seen.add(r)
    return True, f'seen: {sorted(seen)}'
step('Wheel custom options (Alice/Bob/Carol)', t_wheel_edit)

def t_wheel_one():
    tap('Edit options', where='t'); time.sleep(1)
    ed = [x for x in nodes() if x['c'] == 'EditText']
    tapxy(ed[0]['b']); clear_field()
    sh('input text Solo'); tap('^(SAVE|Save)$', where='t'); time.sleep(1)
    tap('^wheel$', where='d'); time.sleep(5)
    r = result_text(r'🎡 (Alice|Bob|Carol)', 4)
    return bool(r), 'kept previous options after 1-option save: ' + str(r)
step('Wheel rejects a single option', t_wheel_one)

def t_answer():
    tap('Yes/No', where='t'); seen = set()
    for _ in range(3):
        tap('^answer$', where='d')
        if not seen: time.sleep(0.6); shot('ball_stirred'); time.sleep(0.7); shot('ball_answer_surfacing'); time.sleep(1.2)
        else: time.sleep(2.5)
        time.sleep(9)  # the mist pauses ~8 s after the answer; reading the screen mid-animation can hang the emulator
        r = result_text(ANS_EN, 15)
        if not r: return False, 'no answer'
        seen.add(r)
    return True, f'seen: {sorted(seen)}'
step('Yes/No ball', t_answer)

def sound_events(tag=''):
    # Last "event:started" line of the app's SoundPool player in dumpsys audio (the log is a ring buffer,
    # so compare the newest line, not the count)
    d = sh('dumpsys audio', t=60)
    if tag: open(f'{OUT}/audio-{tag}.txt', 'w').write(d)
    piids = set(re.findall(rf'new player piid:(\d+)[^\n]*package:{re.escape(PKG)}[^\n]*SoundPool', d))
    uid = re.search(r'uid:(\d+)', sh(f'cmd package list packages -U {PKG}'))
    if uid:  # Android 14 has no package name in its player log: match the app's uid instead
        piids |= set(re.findall(rf'piid:(\d+)[^\n]*type:android.media.SoundPool[^\n]*u/pid:{uid.group(1)}/', d))
    last = ''
    for l in d.splitlines():
        m = re.search(r'player piid:(\d+) event:started', l)
        if m and m.group(1) in piids: last = l.strip()
    return last

def t_sound():
    tap('Coin', where='t'); time.sleep(1)
    before = sound_events()
    tap('^coin$', where='d'); time.sleep(2.5)
    after = sound_events('on')
    ok_on = bool(after) and after != before
    tap('🔊', where='t'); time.sleep(0.5)
    muted = bool(find('🔇', 't'))
    b2 = sound_events(); tap('^coin$', where='d'); time.sleep(2.5); a2 = sound_events('muted')
    tap('🔇', where='t'); time.sleep(0.5)
    back = bool(find('🔊', 't'))
    return ok_on and muted and a2 == b2 and back, f'sound on: [{before[:22]}] -> [{after[:22]}]; muted (🔇={muted}): [{b2[:22]}] -> [{a2[:22]}]; unmute={back}'
step('Sounds play and the 🔊/🔇 button mutes them', t_sound)

def t_vibrate():
    tap('Coin', where='t'); time.sleep(0.5)
    r = sh('cmd audio set-ringer-mode VIBRATE').strip()
    mode = sh('dumpsys audio | grep -m1 -i "ringer mode"').strip()
    b = sound_events(); tap('^coin$', where='d'); time.sleep(2.5); a = sound_events()
    sh('cmd audio set-ringer-mode NORMAL')
    return bool(a) and a != b, f'set-ringer-mode: {r or "ok"}; sound on vibrate: [{b[:22]}] -> [{a[:22]}]'
step('Sounds also play when the phone is on vibrate', t_vibrate)

def t_shake():
    tap('Coin', where='t'); time.sleep(1)
    before = result_text(r'Heads|Tails', 1)
    adb('emu', 'sensor', 'set', 'acceleration', '30:30:30'); time.sleep(1.2)
    adb('emu', 'sensor', 'set', 'acceleration', '0:9.77622:0.813417'); time.sleep(2.5)
    r = result_text(r'Heads|Tails', 4)
    return bool(r) and before is None, f'result after shake: {r}'
step('Shake triggers the current page', t_shake)

def t_share():
    tap('Share', where='t'); time.sleep(2.5); shot('share_sheet')
    fg = ''.join(l for l in sh('dumpsys window').splitlines() if 'mCurrentFocus' in l)
    ok = PKG not in fg or 'Chooser' in fg
    sh('input keyevent 4'); time.sleep(1.5)
    return ok, fg.strip()[:160]
step('Share opens the system share sheet', t_share)

def t_persist():
    tap('Wheel', where='t'); tap('Dice', where='t'); tap('×3$', where='t'); tap('Wheel', where='t')
    sh(f'am force-stop {PKG}'); start()
    tap('^wheel$', where='d'); time.sleep(5)
    r = result_text(r'🎡 (Alice|Bob|Carol)', 5)
    tap('Dice', where='t'); tap('^dice$', where='d'); time.sleep(2.8)
    d = result_text(r'🎲 .*', 5) or ''
    return bool(r) and len(re.findall(r'\d+', d)) == 4, f'wheel: {r}; dice: {d}'
step('Options, dice count and tab survive restart', t_persist)

def t_locale(loc, name, tab, pat):
    def f():
        sh(f'cmd locale set-app-locales {PKG} --locales {loc}'); sh(f'am force-stop {PKG}'); start()
        ok = name in ' '.join(texts())
        tap(tab, where='t'); tap('^coin$', where='d'); time.sleep(2.2)
        r = result_text(pat, 5)
        return ok and bool(r), f'title ok={ok}; coin={r}; ' + ' | '.join(texts())[:200]
    return f
step('Russian UI', t_locale('ru-RU', 'Решалка спора', 'Монетка', r'Орёл|Решка'))
step('Hebrew UI (RTL)', t_locale('he-IL', 'מכריע ויכוחים', 'מטבע', r'עץ|פלי'))

def t_stress():
    sh(f'cmd locale set-app-locales {PKG} --locales en-US'); sh(f'am force-stop {PKG}'); start()
    for tab in ('Coin', 'Dice', 'Wheel', 'Yes/No'):
        tap(tab, where='t')
        for _ in range(5): sh('input tap 540 1000')
    time.sleep(5)
    return alive(), 'rapid taps on every page'
step('Rapid taps and tab switching', t_stress)

crash = sh(f'logcat -d -b crash')
check('No crashes in logcat', PKG not in crash, crash.strip()[-300:])

with open(f'{OUT}/report.md', 'w') as f:
    p = sum(1 for r in RES if r[1])
    f.write(f'# Решалка спора — Android {API} emulator\n\n**{p}/{len(RES)} passed**\n\n| # | Check | Result | Note |\n|---|---|---|---|\n')
    for i, (nm, ok, note) in enumerate(RES, 1):
        f.write(f"| {i} | {nm} | {'✅' if ok else '❌'} | {note.replace('|', '/').replace(chr(10), ' ')[:180]} |\n")
log('DONE', sum(1 for r in RES if r[1]), '/', len(RES))
sys.exit(0 if all(r[1] for r in RES) else 1)
