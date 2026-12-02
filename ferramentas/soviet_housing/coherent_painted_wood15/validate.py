"""Close15 resource/repeatability/native gates before changing the main entry."""
from pathlib import Path
import json,os,subprocess,sys,hashlib
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/coherent-painted-wood15'
TOOLS=ROOT/'ferramentas/soviet_housing/coherent_painted_wood15'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(label,args,env=None,marker=None,expected=0,timeout=180):
    path=UNIT/(label+'.log');assert not path.exists()
    with path.open('x',encoding='utf-8') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    text=path.read_text(encoding='utf-8',errors='replace');print(label,r.returncode,flush=True)
    assert r.returncode==expected,(label,text[-2000:])
    if expected==0:assert all(k not in text for k in ['ERROR:','SCRIPT ERROR','Parse Error']),(label,text[-2000:])
    if marker:assert marker in text,(label,text[-2000:])
def main():
    run('repeat',[sys.executable,str(TOOLS/'build.py'),str(UNIT/'repeat')],marker='COHERENT15_BUILT')
    claim=json.loads((UNIT/'claim.json').read_text());models={}
    for name in claim['sources']:
        a=UNIT/'candidate'/(name+'.glb');b=UNIT/'repeat'/(name+'.glb');assert sha(a)==sha(b)==sha(UNIT/'inspecao'/(name+'.glb'));models[name]=sha(a)
    run('GREEN',[sys.executable,str(TOOLS/'test_material.py'),str(UNIT/'candidate')],marker='COHERENT15_RESOURCE_GREEN')
    run('guard-existing',[sys.executable,str(TOOLS/'build.py'),str(UNIT/'candidate')],expected=1,marker='Fresh owned candidate/repeat required')
    run('guard-outside',[sys.executable,str(TOOLS/'build.py'),str(UNIT.parent/'unowned-wood15-output')],expected=1,marker='Fresh owned candidate/repeat required')
    env=os.environ.copy();viewer=UNIT/'inspecao'
    specs=[('doors','native_checks.gd','DOOR_OUTPUT','BALCONY_DOORS_NATIVE_RESULT'),('generation','generation_checks.gd','VARIANTS_OUTPUT','BALCONY_GENERATION_RESULT')]
    for label,script,key,marker in specs:
        out=UNIT/label;out.mkdir();env[key]=str(out)
        run(label,[ENGINE,'--path',str(viewer),'--resolution','1000x1000','--position','0,0','--log-file',str(out/'engine.log'),'--script','res://'+script],env,marker,timeout=150)
    env['DOOR_ANIMATION_REPORT']=str(UNIT/'animation.json')
    run('animation',[ENGINE,'--headless','--path',str(viewer),'--log-file',str(UNIT/'animation-engine.log'),'--script','res://animation_checks.gd'],env,'DOOR_IMPORTED_ANIMATION_GREEN')
    env['VARIANTS_UI_REPORT']=str(UNIT/'ui.json')
    run('ui',[ENGINE,'--path',str(viewer),'--resolution','1100x846','--position','100,60','--log-file',str(UNIT/'ui-engine.log'),'--script','res://ui_checks.gd'],env,'VARIANTS_UI_RESULT')
    # Reuse the exact tested14 camera-control/far-plane observer on the new meshes.
    shadow=UNIT/'shadow-camera';shadow.mkdir();env['THRESHOLD_OUTPUT']=str(shadow)
    run('shadow-camera',[ENGINE,'--path',str(viewer),'--resolution','1000x1000','--position','0,0','--log-file',str(shadow/'engine.log'),'--script',str(ROOT/'ferramentas/soviet_housing/balcony_threshold_shadow14/checks.gd')],env,'SHADOW14_NATIVE_GREEN')
    run('shadow-pixels',[sys.executable,str(ROOT/'ferramentas/soviet_housing/balcony_threshold_shadow14/test_pixels.py'),str(shadow/'porta-obliqua.png')])
    with (UNIT/'technical.json').open('x',encoding='utf-8') as f:json.dump({'passed':True,'models':models,'repeat_identical':True,'native_executed':True,'campaign_integration':False},f,indent=2)
    print('COHERENT15_VALIDATED')
if __name__=='__main__':main()
