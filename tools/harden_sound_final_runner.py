"""Serialize task-owned native runners and retain process-identity evidence."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for name in ('run_sound_final_nvda_checks.py','run_sound_keyboard_nvda_checks.py'):
    path=ROOT/'tools'/name
    text=path.read_text('utf8')
    text=text.replace('pids=nvda_pids()', '''# Exclusive task-owned lock prevents another probe being mistaken for the owner.
lock_path=OUT/'native-run.lock'
native_lock=lock_path.open('x')
pids=nvda_pids()
(OUT/('keyboard-process-before.json' if 'keyboard' in __file__ else 'process-before.json')).write_text(json.dumps(sorted(pids)), 'utf8')
original_private_process=private_process
def private_process(argv, desktop, timeout_ms):
 profile=Path(argv[argv.index('--config-path')+1]).resolve()
 assert profile.parent== (ROOT/'development_baseline').resolve() and profile.name.startswith('sound-layout-live-')
 assert desktop=='winsta0\\\\AwqatiSound_'+profile.name.replace('-','_')
 # STARTUPINFO.lpDesktop is tested using a child before starting NVDA.
 stamp=profile/'desktop-preflight.json'
 code="import ctypes,json,pathlib;from ctypes import wintypes;u=ctypes.WinDLL('user32');u.GetThreadDesktop.argtypes=[wintypes.DWORD];u.GetThreadDesktop.restype=wintypes.HANDLE;k=ctypes.WinDLL('kernel32');h=u.GetThreadDesktop(k.GetCurrentThreadId());u.GetUserObjectInformationW.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)];b=ctypes.create_unicode_buffer(512);n=wintypes.DWORD();assert u.GetUserObjectInformationW(h,2,b,1024,ctypes.byref(n));pathlib.Path("+repr(str(stamp))+").write_text(json.dumps({'desktop':b.value}))"
 assert original_private_process([sys.executable,'-c',code],desktop,timeout_ms=10000)==0
 assert json.loads(stamp.read_text())['desktop']==desktop.split('\\\\')[1]
 # The launcher only owns the handles returned by CreateProcessW for this child.
 return original_private_process(argv,desktop,timeout_ms=timeout_ms)''')
    text=text.replace('state=dict(personalProfileNotOpened=True,personalNVDAProcessPreserved=pids<=nvda_pids(),activeDesktopNeverSwitched=True)',
        '''after_pids=nvda_pids()
 state=dict(personalProfileNotOpened=True,personalNVDAProcessPreserved=pids<=after_pids,activeDesktopNeverSwitched=True)
 (OUT/('keyboard-process-after.json' if 'keyboard' in __file__ else 'process-after.json')).write_text(json.dumps(sorted(after_pids)), 'utf8')
 native_lock.close();lock_path.unlink()''')
    compile(text,str(path),'exec');path.write_text(text,'utf8')
print('Task-owned native runners now serialize, pin profile/desktop, preflight desktop and retain PID snapshots.')
