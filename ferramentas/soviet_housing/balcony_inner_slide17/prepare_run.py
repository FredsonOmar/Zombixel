"""Prepare17 and exercise the unchanged controls plus explicit inner-depth checks."""
from pathlib import Path
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-inner-slide17'
TOOLS=ROOT/'ferramentas/soviet_housing/balcony_inner_slide17'
ENGINE='C:/Projects/_ferramentas/Godot_v4.7.2-stable_win64.exe'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(label,args,env=None,marker=None,timeout=180):
    path=UNIT/(label+'.log');assert not path.exists()
    with path.open('x',encoding='utf-8') as f:r=subprocess.run(args,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    text=path.read_text(encoding='utf-8',errors='replace');print(label,r.returncode,flush=True)
    assert r.returncode==0 and all(s not in text for s in ['ERROR:','SCRIPT ERROR','Parse Error']),(label,text[-2500:])
    if marker:assert marker in text,(label,text[-2500:])
def main():
    c=json.loads((UNIT/'claim.json').read_text());source=Path(c['source_viewer']);viewer=UNIT/'inspecao';assert not viewer.exists()
    assert sha(UNIT/'candidate/glazed_slide4.glb')==sha(UNIT/'repeat/glazed_slide4.glb')
    assert 'INNER17_RESOURCE_GREEN' in (UNIT/'GREEN.log').read_text()
    viewer.mkdir()
    for p in source.iterdir():
        if p.is_file() and p.suffix in ['.gd','.godot','.tscn']:(viewer/p.name).write_bytes(p.read_bytes())
    for name,record in c['old_models'].items():
        path=UNIT/'candidate/glazed_slide4.glb' if name=='glazed_slide4' else Path(record['path']);os.link(path,viewer/(name+'.glb'))
    p=viewer/'project.godot';text=p.read_text();old='hermes_balcony_window_types16_inspection';assert text.count(old)==1;p.write_text(text.replace(old,'hermes_balcony_inner_slide17_inspection'),encoding='utf-8')
    (viewer/'native_depth.gd').write_bytes((TOOLS/'native_depth.gd').read_bytes())
    for name in ['inspection_free.gd','opening_windows.gd','access_doors.gd','balcony_generator.gd','inspection.tscn']:assert sha(viewer/name)==sha(source/name)
    run('import',[ENGINE,'--headless','--path',str(viewer),'--log-file',str(UNIT/'import-engine.log'),'--editor','--import','--quit'],timeout=240)
    env=os.environ.copy();out=UNIT/'native';out.mkdir();env['WINDOW16_OUTPUT']=str(out)
    run('native-windows',[ENGINE,'--path',str(viewer),'--resolution','1000x1000','--position','0,0','--log-file',str(out/'engine.log'),'--script','res://native_windows.gd'],env,'WINDOW16_NATIVE_GREEN',timeout=150)
    env['WINDOW16_CLIP_REPORT']=str(UNIT/'native-clips.json')
    run('native-clips',[ENGINE,'--headless','--path',str(viewer),'--log-file',str(UNIT/'native-clips-engine.log'),'--script','res://native_clip.gd'],env,'WINDOW16_IMPORTED_CLIP_GREEN')
    env['INNER17_REPORT']=str(UNIT/'native-depth.json')
    run('native-depth',[ENGINE,'--headless','--path',str(viewer),'--log-file',str(UNIT/'native-depth-engine.log'),'--script','res://native_depth.gd'],env,'INNER17_NATIVE_DEPTH_GREEN')
    print('INNER17_NATIVE_COMPLETE')
if __name__=='__main__':main()
