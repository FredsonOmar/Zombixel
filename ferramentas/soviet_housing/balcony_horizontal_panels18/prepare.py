"""First reimported18 review and existing motion acceptance in a private inspector."""
from pathlib import Path
import importlib.util,json,hashlib,os,subprocess
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-horizontal-panels18'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_horizontal_panels18'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(label,args,env=None,marker=None,timeout=180):
    p=UNIT/(label+'.log');assert not p.exists()
    with p.open('x',encoding='utf-8') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    text=p.read_text(encoding='utf-8',errors='replace');print(label,r.returncode,flush=True)
    assert r.returncode==0 and all(x not in text for x in ['ERROR:','SCRIPT ERROR','Parse Error']),(label,text[-2500:])
    if marker:assert marker in text

def main():
    c=json.loads((UNIT/'claim.json').read_text());source=Path(c['source_viewer']);out=UNIT/'inspecao';assert not out.exists();out.mkdir()
    assert sha(UNIT/'candidate/glazed_slide4.glb')==sha(UNIT/'repeat/glazed_slide4.glb')
    for p in source.iterdir():
        if p.is_file() and p.suffix in ['.gd','.godot','.tscn']:(out/p.name).write_bytes(p.read_bytes())
    for name,r in c['old_models'].items():os.link(UNIT/'candidate/glazed_slide4.glb' if name=='glazed_slide4' else Path(r['path']),out/(name+'.glb'))
    p=out/'project.godot';text=p.read_text();old='hermes_balcony_inner_slide17_inspection';assert text.count(old)==1;p.write_text(text.replace(old,'hermes_balcony_horizontal_panels18_inspection'),encoding='utf-8')
    run('import',[ENGINE,'--headless','--path',str(out),'--editor','--import','--quit','--log-file',str(UNIT/'import-engine.log')],timeout=240)
    env=os.environ.copy();capture=UNIT/'review';capture.mkdir();env['PANELS18_OUTPUT']=str(capture)
    run('review',[ENGINE,'--path',str(out),'--resolution','1000x1000','--position','0,0','--script',str(TOOLS/'capture.gd'),'--log-file',str(capture/'engine.log')],env,'PANELS18_CAPTURE_COMPLETE',timeout=120)
    print('PANELS18_REVIEW_READY')
if __name__=='__main__':main()
