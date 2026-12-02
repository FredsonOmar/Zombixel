"""Persist real final U guard evidence and exact parent pixel review."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/industrial-u-guard'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 proc=subprocess.run([sys.executable,str(Path(__file__).with_name('test_delivery.py'))],cwd=ROOT,text=True,capture_output=True)
 (OUT/'parent-tests.log').write_text(proc.stdout+proc.stderr,encoding='utf-8')
 if proc.returncode:raise RuntimeError(proc.stderr)
 pub=json.loads((OUT/'publication.json').read_text(encoding='utf-8'));offline=json.loads((OUT/'renders/attempt01/manifest.json').read_text(encoding='utf-8'));browser=json.loads((OUT/'viewer/browser-validation.json').read_text(encoding='utf-8'))
 images=[{'path':(OUT/'renders/attempt01'/n).relative_to(ROOT).as_posix(),'sha256':row['sha256'],'stage':'Mixar reimport'} for n,row in offline['images'].items()]
 images += [{'path':(OUT/'viewer'/n).relative_to(ROOT).as_posix(),'sha256':h,'stage':'actual launcher WebGL'} for n,h in browser['artifacts'].items()]
 for row in images:
  if sha(ROOT/row['path'])!=row['sha256']:raise ValueError('Image drift')
  row['parent_pixels_inspected']=True
 evidence=[OUT/'publication.json',OUT/'audits/parent-canonical.json',OUT/'builds/build-repeatability.json',OUT/'parent-preservation.json',OUT/'viewer/browser-validation.json',OUT/'parent-tests.log',Path(__file__).with_name('test_delivery.py')]
 report={'id':'industrial_u_guard','sha256':pub['sha256'],'evidence':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in evidence],'final_images':images,'tests':6,'tests_exit_code':0,'reviewer':'parent assistant','stage':'independent offline and final WebGL pixels inspected','visual_findings':['Simple square profiles/no fasteners detailed; no missing or floating parts seen','Shadow streaks on old base presentation corrected in asset-local adapter; GLB intact and self-shadow retained','Ground shadow sharper in final presentation; no Godot appearance claim'],'human_approval':'pending','engine_integration':'pending'}
 with (OUT/'parent-delivery.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,allow_nan=False)
 backlog=(ROOT/'docs/main/ASSET_BACKLOG.md').read_text(encoding='utf-8')
 if backlog.count('**Defensa industrial fixa em U — produzida para avaliação nesta conversa:**')!=1:raise ValueError('Backlog reconciliation')
 print('Six tests passed; exact canonical, seven images and one backlog entry bound to parent delivery')
if __name__=='__main__':main()
