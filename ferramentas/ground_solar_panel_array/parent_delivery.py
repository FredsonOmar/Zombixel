"""Reconcile exact solar artifact, previews, viewer lifecycle and protected baseline."""
from pathlib import Path
import hashlib,importlib.util,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/ground-solar-panel-array'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def main():
 claim=load(ROOT/'ferramentas/ground_solar_panel_array/ownership.json');assert claim['id']=='ground_solar_panel_array' and claim['owner']=='fountain-follow-on-solar-array'
 spec=importlib.util.spec_from_file_location('solar_delivery_inventory',ROOT/'output/independent-structures-batch/verify_delivery.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
 model=ROOT/claim['model'];meta=load(model.with_suffix('.asset.json'));h=sha(model);inv=v.glb_inventory(model)
 assert h==meta['sha256'] and inv['meshes']==meta['meshes'] and inv['triangles']==meta['triangles']
 render=load(OUT/'render-final/render-manifest.json');assert render['model_sha256']==h
 pictures={}
 for view in render['views']:
  p=Path(view['file']);assert p.parent==OUT/'render-final' and sha(p)==view['sha256']
  with Image.open(p) as im:im.load();assert im.size==(1100,1100)
  pictures[p.stem]={'path':p.relative_to(ROOT).as_posix(),'sha256':view['sha256']}
 assert set(pictures)=={'whole','rear_underside','top','detail'}
 browser=load(OUT/'browser-validation.json');assert browser['unchanged_model']['sha256']==h and browser['meshes']==inv['meshes'] and browser['orbit'] and browser['zoom'] and not browser['render_errors']
 assert [r['mode'] for r in browser['results']]==['close','crash','unchanged-reopen']
 for r in browser['results']:assert r['sha256']==h and r['listener_closed'] and r['supervisor_closed'] and r['browser_closed'] and r['launcher_exit']==0
 assert sha(OUT/'review.html')==browser['unchanged_page']['sha256']
 for name,flag in [('canonical-geometry.json','passed'),('canonical-normal.json','pass'),('canonical-resource.json','status')]:
  r=load(OUT/name);assert r['sha256']==h and (r[flag]=='pass' if flag=='status' else r[flag])
 baseline=load(OUT/'protected-baseline.json');observations=[]
 for rel,d in baseline.items():
  p=ROOT/rel;actual=sha(p) if p.is_file() else None
  if actual!=d:observations.append({'path':rel,'baseline_sha256':d,'current_sha256':actual,'attribution':'Observation only; writer not established'})
 old=load(ROOT/'output/outdoor-volleyball-court/parent-delivery.json');models=old['previous_thirteen_models']+[{'path':old['item']['model']}];assert len(models)==len({m['path'] for m in models})==14
 previous=[{'path':m['path'],'unchanged':sha(ROOT/m['path'])==baseline[m['path']]} for m in models]
 protected=[x for x in observations if not x['path'].startswith('assets/environment_3d/')]
 item={'id':claim['id'],'label':claim['label'],'model':claim['model'],'sha256':h,'inventory':inv,'renders':pictures,'browser_passed':True,'html_bytes':(OUT/'review.html').stat().st_size,'engine_verified':False,'human_appearance_approved':False,'integrated':False}
 result={'passed':not protected and all(x['unchanged'] for x in previous),'item':item,'previous_fourteen_models':previous,'baseline_files':len(baseline),'baseline_unchanged':len(baseline)-len(observations),'differences_not_restored':observations,'protected_nonasset_changes':protected,'central_stop_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),'scope':'Static resources/geometry/renders/browser only; no engine, gameplay, engineering or human appearance acceptance'}
 assert load(ROOT/'ferramentas/ground_solar_panel_array/ownership.json')==claim
 (OUT/'parent-delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'passed':result['passed'],'sha256':h,'triangles':inv['triangles'],'meshes':inv['meshes'],'baseline_unchanged':result['baseline_unchanged'],'baseline_files':len(baseline),'differences':[r['path'] for r in observations]},indent=2));raise SystemExit(0 if result['passed'] else 1)
if __name__=='__main__':main()
