"""Verify real VBS, owned HWND, rendered correction, normal close and reopen."""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,subprocess,time
from ctypes import wintypes as W
import psutil
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/commercial-office-tower/revision-08';PROJECT=OUT/'godot-inspection'
ENTRY=ROOT/'Abrir edificio comercial - revestimento corrigido.vbs'
def module(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def foreign():
    return {str(p.pid):{'created':p.info['create_time'],'args':p.info['cmdline']} for p in psutil.process_iter(['name','cmdline','create_time']) if (p.info['name'] or '').lower().startswith('godot') and str(PROJECT) not in (p.info['cmdline'] or [])}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='launcher-acceptance');parser.add_argument('--native-qa',action='store_true');args=parser.parse_args()
    target=(OUT/args.out).resolve();target.relative_to(OUT);assert target!=OUT;target.mkdir(exist_ok=False)
    old=module('native07_helpers',ROOT/'ferramentas/commercial_office_tower/native07/verify_launcher.py')
    capture=module('owned_window_capture',ROOT/'ferramentas/soviet_housing/coherent_painted_wood15/exercise_ready.py').capture
    lock=module('finite_lock08',ROOT/'output/validation/residential-quality/queued_byte_lock.py').NativeByteLock('C:/Projects/regression-automation/state/execution.lock')
    before_foreign=foreign();results=[]
    try:
        if not lock.acquire(time.monotonic()+90):raise RuntimeError('Native executor busy; no test launch')
        for record in before_foreign.values():
            a=[x.replace(chr(92),'/') for x in record['args'] or []]
            if not ('C:/Projects/jogo godot 2/output/smooth-frame-junction34/candidate' in a and 'res://inspection.tscn' in a and '--headless' not in a):raise RuntimeError('Foreign native workload; not interrupted')
        if args.native_qa:
            qa=target/'native-qa';qa.mkdir()
            engine='C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe'
            with (target/'native-qa.log').open('xb') as stream:
                child=subprocess.Popen([engine,'--path',str(PROJECT),'--audio-driver','Dummy','--resolution','1280x900','--','--out='+str(qa)],cwd=PROJECT,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
                try:code=child.wait(180)
                except subprocess.TimeoutExpired:child.kill();child.wait(15);raise
            text=(target/'native-qa.log').read_text(encoding='utf8',errors='replace')
            assert code==0 and not any(s in text for s in ['SCRIPT ERROR','ERROR:','Parse Error']),text
            report=json.loads((qa/'native-report.json').read_text());assert report['count']>555 and report['failures']==0
        for cycle in ['first-open','reopen']:
            folder=target/cycle;folder.mkdir();started=time.time();proc=None;record=None;hwnd=None
            child=subprocess.Popen(['C:/Windows/System32/cscript.exe','//nologo',str(ENTRY)],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    f=OUT/'viewer-session.json'
                    if f.exists():
                        candidate=json.loads(f.read_text())
                        if candidate['opened_at']>=started and 'pid' in candidate:record=candidate;break
                    if child.poll() is not None:raise RuntimeError('Entry exited before readiness')
                    time.sleep(.1)
                assert record is not None
                proc=psutil.Process(record['pid']);assert proc.create_time()==record['created'] and str(PROJECT) in proc.cmdline()
                log=Path(record['session'])/'runtime.log'
                while time.monotonic()<deadline:
                    text=log.read_text(encoding='utf8',errors='replace') if log.exists() else ''
                    assert not any(x in text for x in ['SCRIPT ERROR','ERROR:','Parse Error']),text
                    windows=old.windows(proc.pid)
                    if windows and 'COMMERCIAL_COATING_READY batches=33 materials=9' in text:
                        hwnd=windows[0];image=capture(hwnd,None);image.save(folder/'ready-window.png');break
                    time.sleep(.15)
                assert hwnd is not None,'Rendered correction window missing'
                user=ctypes.windll.user32;user.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]
                assert user.PostMessageW(hwnd,0x10,0,0);proc.wait(20);assert child.wait(20)==0
                final=json.loads((OUT/'viewer-session.json').read_text());assert final['pid']==record['pid'] and final['closed_at']>=started and final['exit']==0
                results.append({'cycle':cycle,'pid':proc.pid,'created':record['created'],'hwnd':hwnd,'capture':str(folder/'ready-window.png'),'capture_sha256':sha(folder/'ready-window.png'),'normal_close':True,'supervisor_exit':0})
            finally:
                if proc is not None:
                    try:
                        if proc.is_running() and proc.create_time()==record['created']:
                            if hwnd:ctypes.windll.user32.PostMessageW(hwnd,0x10,0,0)
                            else:proc.terminate()
                            proc.wait(20)
                    except psutil.NoSuchProcess:pass
        remaining=[p.pid for p in psutil.process_iter(['name','cmdline']) if 'godot' in (p.info['name'] or '').lower() and str(PROJECT) in (p.info['cmdline'] or [])]
        assert not remaining
        after=foreign();assert all(after.get(pid)==v for pid,v in before_foreign.items()),'Unrelated window changed while verifying'
        result={'passed':True,'results':results,'foreign_before':before_foreign,'foreign_after':after,'owned_processes_remaining':remaining,'launcher_sha256':sha(ENTRY),'supervisor_sha256':sha(Path(__file__).with_name('launch.py')),'human_appearance_approved':False}
        (target/'report.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result))
    finally:lock.close()
if __name__=='__main__':main()
