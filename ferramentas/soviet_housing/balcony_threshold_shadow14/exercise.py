"""Exercise primary14 VBS and close only its exact PID/create-time HWND."""
from pathlib import Path
import importlib.util,json,ctypes,psutil
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
def main():
    out=UNIT/'launcher';out.mkdir()
    s=importlib.util.spec_from_file_location('threshold14_launcher_helper',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
    assert s is not None and s.loader is not None
    h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
    setattr(h,'UNIT',out);setattr(h,'PROJECT',UNIT/'inspecao')
    h.main()
    record=json.loads((out/'launcher-runtime.json').read_text());pid=record['process']['pid'];process=psutil.Process(pid)
    assert process.create_time()==record['process']['create_time']
    args=process.cmdline();assert str(UNIT/'inspecao') in args and 'res://inspection.tscn' in args
    user=ctypes.windll.user32;user.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p]
    assert user.PostMessageW(record['window'],0x10,None,None)
    process.wait(timeout=20)
    leftovers=[]
    for p in psutil.process_iter(['pid','name','cmdline']):
        if 'godot' not in (p.info['name'] or '').lower():continue
        if str(UNIT/'inspecao') in (p.info['cmdline'] or []):leftovers.append(p.info['pid'])
    assert not leftovers,leftovers
    (out/'normal-close.json').write_text(json.dumps({'passed':True,'pid':pid,'create_time':record['process']['create_time'],'WM_CLOSE':True,'owned_processes_remaining':leftovers},indent=2),encoding='utf-8')
    print('THRESHOLD14_LAUNCHER_CLOSED',pid)
if __name__=='__main__':main()
