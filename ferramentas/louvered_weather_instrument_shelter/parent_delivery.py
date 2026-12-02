"""Final louvered-shelter/baseline reconciliation without restoring foreign concurrent edits."""
from pathlib import Path
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/louvered-weather-instrument-shelter'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 claim=load(ROOT/'ferramentas/louvered_weather_instrument_shelter/ownership.json');assert claim['id']=='louvered_weather_instrument_shelter' and claim['owner']=='fountain-follow-on-louvered-shelter'
 p=ROOT/'output/independent-structures-batch/verify_delivery.py';s=importlib.util.spec_from_file_location('booth_final_delivery',p);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);item=v.verify_item(claim)
 baseline=load(OUT/'protected-baseline.json');observations=[]
 for rel,h in baseline.items():
  p=ROOT/rel;actual=sha(p) if p.is_file() else None
  if actual==h:continue
  row={'path':rel,'baseline_sha256':h,'current_sha256':actual,'attribution':'Observed difference only; writer not established'}
  if rel.startswith('assets/environment_3d/'):
   ownership=ROOT/'ferramentas'/Path(rel).parts[2]/'ownership.json'
   if ownership.is_file():row['namespace_owner']=load(ownership).get('owner')
   metadata=p.with_suffix('.asset.json')
   if metadata.is_file():row.update(current_metadata_sha256=load(metadata).get('sha256'),current_metadata_matches=load(metadata).get('sha256')==actual)
  observations.append(row)
 old=load(ROOT/'output/concrete-storm-drain-catch-basin/parent-delivery.json');models=old['previous_twenty_models']+[{'path':old['item']['model']}]
 assert len(models)==21 and len({m['path'] for m in models})==21
 previous=[{'path':m['path'],'unchanged':sha(ROOT/m['path'])==baseline[m['path']]} for m in models]
 protected=[r for r in observations if not r['path'].startswith('assets/environment_3d/')]
 result={'passed':not protected and all(m['unchanged'] for m in previous),'item':item,'previous_twenty_one_models':previous,'baseline_files':len(baseline),'baseline_unchanged':len(baseline)-len(observations),'differences_not_restored':observations,'protected_nonasset_changes':protected,'central_stop_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'scope':'Static artifact/render/browser delivery only, no Godot, human appearance, structural or gameplay acceptance.'}
 assert load(ROOT/'ferramentas/louvered_weather_instrument_shelter/ownership.json')==claim
 (OUT/'parent-delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps({'passed':result['passed'],'sha256':item['sha256'],'meshes':item['inventory']['meshes'],'triangles':item['inventory']['triangles'],'baseline_unchanged':result['baseline_unchanged'],'baseline_files':len(baseline),'differences':[r['path'] for r in observations]},indent=2));raise SystemExit(0 if result['passed'] else 1)
if __name__=='__main__':main()