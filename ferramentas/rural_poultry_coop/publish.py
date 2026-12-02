"""Publish only a current-hash audited and rendered candidate, no overwrite."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
def main():
 own=json.loads((ROOT/'ferramentas/rural_poultry_coop/ownership.json').read_text(encoding='utf8'));assert own['owner']=='water-tower-footbridge-continuous-structures'
 o=ROOT/'output/rural-poultry-coop';candidate=o/'candidate.glb'; raw=candidate.read_bytes();h=hashlib.sha256(raw).hexdigest()
 meta=json.loads((o/'candidate.json').read_text(encoding='utf8')); audit=json.loads((o/'current-audit.json').read_text(encoding='utf8')); geo=json.loads((o/'geometry-report.json').read_text(encoding='utf8'));renders=json.loads((o/'render-manifest.json').read_text(encoding='utf8'))
 assert meta['sha256']==audit['sha256']==geo['model_sha256']==renders['model_sha256']==h and audit['status']==geo['status']=='PASS'
 assert {r['view'] for r in renders['images']}=={'general','opposite','access'}
 for r in renders['images']:
  p=o/r['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];im=Image.open(p);im.load()
 for src in meta['sources']:
  p=ROOT/src['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==src['sha256'];im=Image.open(p);im.load()
 folder=ROOT/'assets/environment_3d/rural_poultry_coop';target=folder/'galinheiro_rural.glb';metadata=target.with_suffix('.asset.json')
 if target.exists() or metadata.exists():
  if not target.is_file() or not metadata.is_file() or hashlib.sha256(target.read_bytes()).hexdigest()!=h or json.loads(metadata.read_text(encoding='utf8')).get('sha256')!=h:
   raise FileExistsError('Refusing to overwrite differing or incomplete canonical asset')
  print('PUBLISHED_ALREADY_MATCHES',h,str(target));return
 folder.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 meta.update({'status':'published for human visual review; not imported or integrated','bounds_mixar_xyz':geo['world_bounds_xyz'],'audit':'output/rural-poultry-coop/current-audit.json','geometry':'output/rural-poultry-coop/geometry-report.json','render_manifest':'output/rural-poultry-coop/render-manifest.json'})
 metadata.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf8');assert hashlib.sha256(target.read_bytes()).hexdigest()==h
 print('PUBLISHED',h,str(target))
if __name__=='__main__':main()
