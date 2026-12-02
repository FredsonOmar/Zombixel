"""Exercise the actual native double-click entry twice, capture its own HWND, close normally."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,subprocess,time
from ctypes import wintypes as W
import psutil
from PIL import ImageStat
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-07';PROJECT=OUT/'godot-inspection'
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def windows(pid):
    user=ctypes.windll.user32;result=[]
    callback_type=ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    user.GetWindowThreadProcessId.argtypes=[W.HWND,ctypes.POINTER(W.DWORD)]
    user.IsWindowVisible.argtypes=[W.HWND];user.GetWindowRect.argtypes=[W.HWND,ctypes.POINTER(W.RECT)]
    def visit(hwnd,_):
        p=W.DWORD();user.GetWindowThreadProcessId(hwnd,ctypes.byref(p))
        if p.value==pid and user.IsWindowVisible(hwnd):
            rect=W.RECT();user.GetWindowRect(hwnd,ctypes.byref(rect))
            if rect.right-rect.left>500 and rect.bottom-rect.top>500:result.append(int(hwnd))
        return True
    callback=callback_type(visit);user.EnumWindows(callback,0);return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='launcher-acceptance');args=parser.parse_args()
    target=(OUT/args.out).resolve();target.relative_to(OUT)
    if target==OUT:raise ValueError('Fresh acceptance child required')
    target.mkdir(exist_ok=False)
    central=module('tower07_launcher_lock',Path('C:/Projects/regression-automation/automation.py'))
    capture=module('tower07_hwnd_capture',ROOT/'ferramentas/soviet_housing/coherent_painted_wood15/exercise_ready.py').capture
    results=[]
    with central.ProcessLock(Path('C:/Projects/regression-automation/state/execution.lock')) as lock:
        if not lock.acquired:raise RuntimeError('Native executor occupied; no launch')
        foreign=[p.pid for p in psutil.process_iter(['name']) if 'godot' in (p.info['name'] or '').lower()]
        if foreign:raise RuntimeError('Foreign Godot windows/processes active; not interrupted: '+str(foreign))
        for cycle in ['first-open','reopen']:
            folder=target/cycle;folder.mkdir();before=time.time();child=None;proc=None;hwnd=None
            try:
                child=subprocess.Popen(['C:/Windows/System32/cscript.exe','//nologo',str(ROOT/'Abrir edificio comercial no Godot.vbs')],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                deadline=time.monotonic()+75;record=None
                while time.monotonic()<deadline:
                    state=OUT/'viewer-session.json'
                    if state.is_file():
                        candidate=json.loads(state.read_text())
                        if candidate['opened_at']>=before and 'pid' in candidate:record=candidate;break
                    if child.poll() is not None:raise RuntimeError('Native launcher exited before session readiness')
                    time.sleep(.15)
                assert record is not None
                proc=psutil.Process(record['pid']);assert proc.create_time()==record['created'] and str(PROJECT) in proc.cmdline()
                log=Path(record['session'])/'runtime.log'
                while time.monotonic()<deadline:
                    text=log.read_text(encoding='utf8',errors='replace') if log.exists() else ''
                    assert not any(t in text for t in ['SCRIPT ERROR','ERROR:','Parse Error']),text
                    found=windows(proc.pid)
                    if 'COMMERCIAL_NATIVE_READY selected_batches=20 renderer=forward_plus' in text and found:
                        hwnd=found[0];image=capture(hwnd,None)
                        if max(ImageStat.Stat(image.crop((20,45,min(700,image.width),min(170,image.height)))).stddev)>10:
                            image.save(folder/'ready-window.png');break
                    time.sleep(.2)
                else:raise RuntimeError('Rendered native model/control window never became ready')
                identity={'pid':proc.pid,'created':proc.create_time(),'project':str(PROJECT),'window':hwnd,'capture':str(folder/'ready-window.png'),'capture_sha256':sha(folder/'ready-window.png'),'dimensions':list(image.size),'session':record['session']}
                user=ctypes.windll.user32;user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
                assert user.PostMessageW(hwnd,0x10,0,0);proc.wait(20);assert child.wait(20)==0
                final=json.loads((OUT/'viewer-session.json').read_text());assert final['pid']==identity['pid'] and final['created']==identity['created'] and final['closed_at']>=record['opened_at'] and final['exit']==0
                identity['normal_close']=True;identity['supervisor_exit']=0;results.append(identity)
            finally:
                if proc is not None:
                    try:
                        if proc.is_running() and proc.create_time()==record['created']:
                            if hwnd:
                                ctypes.windll.user32.PostMessageW(hwnd,0x10,0,0)
                                proc.wait(20)
                            else:proc.terminate();proc.wait(20)
                    except psutil.NoSuchProcess:pass
        remaining=[p.pid for p in psutil.process_iter(['name','cmdline']) if 'godot' in (p.info['name'] or '').lower() and str(PROJECT) in (p.info['cmdline'] or [])]
        assert not remaining
    report={'passed':True,'results':results,'normal_close_and_reopen':True,'launcher_sha256':sha(ROOT/'Abrir edificio comercial no Godot.vbs'),'supervisor_sha256':sha(Path(__file__).with_name('launch.py')),'owned_processes_remaining':remaining,'model_sha256':sha(PROJECT/'model.glb'),'human_appearance_approved':False}
    (target/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
