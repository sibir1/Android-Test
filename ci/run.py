import os, re, subprocess, time, sys
from pathlib import Path
import ui

def package_name():
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools'
    aapt=sorted(tools.glob('*/aapt2'))[-1]
    info=subprocess.check_output([aapt,'dump','badging','app.apk'],text=True)
    name=re.search(r"^package: name='([a-zA-Z0-9_.]+)'",info,re.M)
    if not name: raise ValueError("Unsupported package name")
    return name[1]

def launch():
    ui.adb('install','-t','app.apk')
    ui.adb('logcat','-c')
    ui.shell('monkey','-p',ui.PKG,'-c','android.intent.category.LAUNCHER','1')
    for i in range(3):
        time.sleep(4)
        ui.capture('launch-'+str(i+1))
        state=ui.shell('dumpsys','activity','activities').decode(errors='replace')
        if not any(ui.PKG+'/' in line and 'resumedactivity' in line.lower() for line in state.splitlines()):
            raise RuntimeError('App not in foreground. Check screenshots for permission prompts or crash.')
        ui.lines.append('- OK foreground +'+str((i+1)*4)+'s')

if __name__=='__main__':
    name=package_name()
    if os.environ['SUITE']=='apk':
        ui.PKG=name
        ui.test=launch
    elif os.environ['SUITE']!='pdf' or name!=ui.PKG:
        sys.exit('Select apk for generic launch or supply matching debug APK.')
    ui.main()
