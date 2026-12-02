"""Verify the actual16 entry and a rendered ready frame, then close only owned PID."""
from pathlib import Path
import ctypes,importlib.util,json,time,psutil
from PIL import ImageStat
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);assert s and s.loader
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def main():
    out=UNIT/'launcher';out.mkdir()
    h=load('window16_launch_helper',ROOT/'ferramentas/soviet_housing/symmetric_center03/exercise_launcher.py')
    capture=load('window16_capture_helper',ROOT/'ferramentas/soviet_housing/coherent_painted_wood15/exercise_ready.py').capture
    setattr(h,'UNIT',out);setattr(h,'PROJECT',UNIT/'inspecao');h.main()
    r=json.loads((out/'launcher-runtime.json').read_text());p=psutil.Process(r['process']['pid']);assert p.create_time()==r['process']['create_time'] and str(UNIT/'inspecao') in p.cmdline()
    ready=False;spread=0.0;deadline=time.monotonic()+60
    try:
        while time.monotonic()<deadline:
            image=capture(r['window'],None);spread=max(ImageStat.Stat(image.crop((20,45,600,135))).stddev)
            if spread>10:
                image.save(out/'ready-window.png');ready=True;break
            time.sleep(.25)
        assert ready,'Inspection controls not rendered'
    finally:
        if p.is_running():
            assert p.create_time()==r['process']['create_time']
            u=ctypes.windll.user32;u.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_void_p]
            assert u.PostMessageW(r['window'],0x10,None,None);p.wait(timeout=20)
    remaining=[x.info['pid'] for x in psutil.process_iter(['pid','name','cmdline']) if 'godot' in (x.info['name'] or '').lower() and str(UNIT/'inspecao') in (x.info['cmdline'] or [])]
    assert not remaining
    text=(UNIT/'inspecao/visualizacao-secao-simetrica.log').read_text(encoding='utf-8',errors='replace');assert all(k not in text for k in ['ERROR:','SCRIPT ERROR','Parse Error'])
    with (out/'acceptance.json').open('x',encoding='utf-8') as f:json.dump({'passed':ready,'ready_capture':str(out/'ready-window.png'),'pid':r['process']['pid'],'create_time':r['process']['create_time'],'control_region_stddev':spread,'normal_close':True,'owned_processes_remaining':remaining,'unrelated_processes_not_signalled':True},f,indent=2)
    print('WINDOW16_LAUNCHER_READY',out/'ready-window.png')
if __name__=='__main__':main()
