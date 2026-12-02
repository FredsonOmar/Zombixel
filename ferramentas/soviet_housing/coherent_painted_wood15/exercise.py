"""Actual15 VBS launch, exact-owned window capture and normal-close check."""
from pathlib import Path
import importlib.util,json,ctypes,psutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
def main():
    out=UNIT/'launcher';out.mkdir()
    s=importlib.util.spec_from_file_location('wood15_launcher',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py');assert s is not None and s.loader is not None
    h=importlib.util.module_from_spec(s);s.loader.exec_module(h);setattr(h,'UNIT',out);setattr(h,'PROJECT',UNIT/'inspecao');h.main()
    r=json.loads((out/'launcher-runtime.json').read_text());p=psutil.Process(r['process']['pid']);assert p.create_time()==r['process']['create_time']
    assert str(UNIT/'inspecao') in p.cmdline() and 'res://inspection.tscn' in p.cmdline()
    u=ctypes.windll.user32;u.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p]
    assert u.PostMessageW(r['window'],0x10,None,None);p.wait(timeout=20)
    remaining=[x.info['pid'] for x in psutil.process_iter(['pid','name','cmdline']) if 'godot' in (x.info['name'] or '').lower() and str(UNIT/'inspecao') in (x.info['cmdline'] or [])]
    assert not remaining
    with (out/'normal-close.json').open('x',encoding='utf-8') as f:json.dump({'passed':True,'pid':r['process']['pid'],'create_time':r['process']['create_time'],'WM_CLOSE':True,'owned_processes_remaining':remaining,'unrelated_processes_not_signalled':True},f,indent=2)
    print('COHERENT15_LAUNCHER_GREEN',r['process']['pid'])
if __name__=='__main__':main()
