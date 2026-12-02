"""Parent stage runner; immutable logs and separately resumable gates."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-window-types16'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_window_types16'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(label,args,env=None,marker=None,timeout=180):
    path=UNIT/(label+'.log');assert not path.exists(),str(path)
    with path.open('x',encoding='utf-8') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    text=path.read_text(encoding='utf-8',errors='replace');print(label,r.returncode,flush=True)
    assert r.returncode==0 and all(s not in text for s in ['ERROR:','SCRIPT ERROR','Parse Error']),(label,text[-3000:])
    if marker:assert marker in text,(label,text[-3000:])
def main():
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['resource','prepare','native']);args=parser.parse_args()
    if args.phase=='resource':
        for name in ['glazed_slide4','glazed_outward2']:assert sha(UNIT/'corrected-a'/(name+'.glb'))==sha(UNIT/'corrected-b'/(name+'.glb'))
        run('corrected-resource-GREEN',[sys.executable,str(TOOLS/'test_windows.py'),str(UNIT/'corrected-a')],marker='WINDOW16_RESOURCE_GREEN')
        run('corrected-repeat-GREEN',[sys.executable,str(TOOLS/'test_windows.py'),str(UNIT/'corrected-b')],marker='WINDOW16_RESOURCE_GREEN')
    elif args.phase=='prepare':
        run('prepare',[sys.executable,str(TOOLS/'prepare.py')],marker='WINDOW16_INSPECTOR_PREPARED')
        run('import',[ENGINE,'--headless','--path',str(UNIT/'inspecao'),'--log-file',str(UNIT/'import-engine.log'),'--editor','--import','--quit'],timeout=240)
    else:
        out=UNIT/'native';out.mkdir();env=os.environ.copy();env['WINDOW16_OUTPUT']=str(out)
        run('native-windows',[ENGINE,'--path',str(UNIT/'inspecao'),'--resolution','1000x1000','--position','0,0','--log-file',str(out/'engine.log'),'--script','res://native_windows.gd'],env,'WINDOW16_NATIVE_GREEN',timeout=150)
        env['WINDOW16_CLIP_REPORT']=str(UNIT/'native-clips.json')
        run('native-clips',[ENGINE,'--headless','--path',str(UNIT/'inspecao'),'--log-file',str(UNIT/'native-clips-engine.log'),'--script','res://native_clip.gd'],env,'WINDOW16_IMPORTED_CLIP_GREEN')
        doors=UNIT/'doors';doors.mkdir();env['DOOR_OUTPUT']=str(doors)
        run('native-doors',[ENGINE,'--path',str(UNIT/'inspecao'),'--resolution','1000x1000','--position','0,0','--log-file',str(doors/'engine.log'),'--script','res://native_checks.gd'],env,'BALCONY_DOORS_NATIVE_RESULT',timeout=150)
    print('WINDOW16_PHASE_GREEN',args.phase)
if __name__=='__main__':main()
