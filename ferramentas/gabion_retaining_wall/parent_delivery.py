"""Reconcile published gabion, actual viewer evidence and protected baseline."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/gabion-retaining-wall'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 claim=load(ROOT/'ferramentas/gabion_retaining_wall/ownership.json');assert claim['id']=='gabion_retaining_wall' and claim['owner']=='fountain-follow-on-gabion-wall'
 path=ROOT/'output/independent-structures-batch/verify_delivery.py';s=importlib.util.spec_from_file_location('gabion_delivery_verifier',path);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);item=v.verify_item(claim)
 baseline=load(OUT/'protected-baseline.json');differences=[]
 for rel,h in baseline.items():
  p=ROOT/rel;actual=sha(p) if p.is_file() else None
  if actual==h:continue
  row={'path':rel,'baseline_sha256':h,'current_sha256':actual,'attribution':'Observed difference only; writer not established'}
  if rel.startswith('assets/environment_3d/'):
   namespace=Path(rel).parts[2];ownership=ROOT/'ferramentas'/namespace/'ownership.json'
   if ownership.is_file():row['namespace_owner']=load(ownership).get('owner')
   meta=p.with_suffix('.asset.json')
   if meta.is_file():row.update(current_metadata_sha256=load(meta).get('sha256'),current_metadata_matches=load(meta).get('sha256')==actual)
  differences.append(row)
 previous=load(ROOT/'output/freight-storage-container/parent-delivery.json');old=previous['previous_nine_models']+[{'path':previous['item']['model']}]
 assert len(old)==10 and len({x['path'] for x in old})==10
 protected_previous=[{'path':x['path'],'unchanged':sha(ROOT/x['path'])==baseline[x['path']]} for x in old]
 protected_changes=[r for r in differences if not r['path'].startswith('assets/environment_3d/')]
 result={'passed':not protected_changes and all(x['unchanged'] for x in protected_previous),'item':item,'baseline_files':len(baseline),'baseline_unchanged':len(baseline)-len(differences),'differences_not_restored':differences,'protected_nonasset_changes':protected_changes,'previous_ten_models':protected_previous,'central_stop_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'scope':'Static resource/geometry/render/browser delivery. No human aesthetic, Godot, structural, collision or gameplay acceptance.'}
 assert load(ROOT/'ferramentas/gabion_retaining_wall/ownership.json')==claim
 (OUT/'parent-delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps({'passed':result['passed'],'sha256':item['sha256'],'meshes':item['inventory']['meshes'],'triangles':item['inventory']['triangles'],'baseline_unchanged':result['baseline_unchanged'],'baseline_files':len(baseline),'differences':[r['path'] for r in differences]},indent=2));raise SystemExit(0 if result['passed'] else 1)
if __name__=='__main__':main()
