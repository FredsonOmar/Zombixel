"""Run append-only native14 presentation/door tests; never central regression."""
from pathlib import Path
import json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-threshold-shadow14'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_threshold_shadow14'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def run(label,args,env=None,marker=None,timeout=180,expected=0):
    log=UNIT/(label+'.log');assert not log.exists()
    with log.open('x',encoding='utf-8') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    text=log.read_text(encoding='utf-8',errors='replace')
    print(label,r.returncode,flush=True)
    assert r.returncode==expected,(label,text[-2000:])
    if expected==0:assert all(x not in text for x in ['SCRIPT ERROR','ERROR:','Parse Error']),(label,text[-2000:])
    if marker:assert marker in text,(label,text[-2000:])
    return text

def main():
    run('pixel-RED',[sys.executable,str(TOOLS/'test_pixels.py'),str(UNIT/'diagnostic/baseline13.png'),'--baseline'],expected=1)
    viewer=UNIT/'inspecao'
    run('import',[ENGINE,'--headless','--path',str(viewer),'--log-file',str(UNIT/'import-engine.log'),'--editor','--import','--quit'],timeout=240)
    captures=UNIT/'captures';captures.mkdir()
    env=os.environ.copy();env['THRESHOLD_OUTPUT']=str(captures)
    run('shadow-native',[ENGINE,'--path',str(viewer),'--resolution','1000x1000','--position','0,0','--log-file',str(UNIT/'shadow-engine.log'),'--script',str(TOOLS/'checks.gd')],env,'SHADOW14_NATIVE_GREEN',timeout=120)
    run('pixel-GREEN',[sys.executable,str(TOOLS/'test_pixels.py'),str(captures/'porta-obliqua.png')])
    doors=UNIT/'doors';doors.mkdir();env['DOOR_OUTPUT']=str(doors)
    run('doors-native',[ENGINE,'--path',str(viewer),'--resolution','1000x1000','--position','0,0','--log-file',str(UNIT/'doors-engine.log'),'--script','res://native_checks.gd'],env,'BALCONY_DOORS_NATIVE_RESULT',timeout=120)
    print('THRESHOLD14_NATIVE_COMPLETE')
if __name__=='__main__':main()
