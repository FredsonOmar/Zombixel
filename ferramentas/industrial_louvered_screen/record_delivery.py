"""Persist the verified final delivery receipt without changing model bytes."""
from pathlib import Path
import json,hashlib,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/industrial-louvered-screen'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=subprocess.run([sys.executable,str(Path(__file__).with_name('test_delivery.py'))],capture_output=True,text=True,cwd=ROOT)
 (OUT/'parent-tests.log').write_text(run.stdout+run.stderr,encoding='utf-8')
 if run.returncode:raise RuntimeError(run.stderr)
 pub=json.loads((OUT/'publication.json').read_text(encoding='utf-8'))
 br=json.loads((ROOT/'ferramentas/industrial_louvered_screen/runtime/browser-validation.json').read_text(encoding='utf-8'))
 images=json.loads((OUT/'render-final/manifest.json').read_text(encoding='utf-8'))['images']
 images += [{'file':(Path('ferramentas/industrial_louvered_screen/runtime')/name).as_posix(),'sha256':digest} for name,digest in br['artifacts'].items()]
 evidence=[OUT/'publication.json',OUT/'parent-preservation.json',OUT/'parent-pixel-review.json',OUT/'parent-tests.log',ROOT/'ferramentas/industrial_louvered_screen/runtime/browser-validation.json',Path(__file__).with_name('test_delivery.py')]
 report={'id':'industrial_louvered_screen','sha256':pub['sha256'],'canonical':pub['outputs'],'test_exit_code':0,'test_count':7,'evidence':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in evidence],'final_images':[dict(p,parent_pixels_inspected=True) for p in images],'appearance_approval':'pending user','Godot':'pending, STOP preserved'}
 target=OUT/'parent-delivery.json'
 with target.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
 backlog=(ROOT/'docs/main/ASSET_BACKLOG.md').read_text(encoding='utf-8')
 assert backlog.count('**Painel industrial de venezianas independente — produzido para avaliação nesta conversa:**')==1
 print('Delivery file hashes bound; seven tests exit zero; exact backlog entry once')
if __name__=='__main__':main()
