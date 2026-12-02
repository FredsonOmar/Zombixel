"""Reserve one distinct gabion wall after verified container delivery."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
ID='gabion_retaining_wall';OWNER='fountain-follow-on-gabion-wall'

def main():
 previous=json.loads((ROOT/'output/freight-storage-container/parent-delivery.json').read_text(encoding='utf8'))
 assert previous['passed'] and previous['item']['sha256']=='21c69fd0468bb29d00d0b2d1a0c36cb1019986fd16b8a268a061f34a1daa1a5a'
 # Review all current JSON manifests/claims for the actual target, not just folders.
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(x in p.parts for x in ('node_modules','browser-profile','vendor')):continue
  text=p.read_text(encoding='utf8').lower()
  assert not any(term in text for term in (ID,'gabion','gabião')), 'Possible prior reservation: '+str(p)
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Muro de gabião de pedra','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/muro_gabiao.glb','authorization':'Standing user goal vá fazendo sem parar: one original static environmental structure at a time, no intermediate appearance gate; no engine integration or external generation credits','scope':'One original low straight gabion-wall module: three contiguous wire-cage cells over a narrow supported base, actual open metal lattice on front/back/ends/top with corner/frame members and separators, filled with distinct original closed faceted stones contained inside the cage. Approximate artistic envelope 3.2 x 0.7 x 1.1 m, not a user dimension limit or retaining/engineering specification. No terrain/slope, road, vegetation, water, signage, brand, gameplay, demolition variants or physics. Not a concrete wall, fence gate, storage bay or fountain. Local Mixar/bpy script geometry; existing appropriate mineral PBR or honest restrained analytic materials; no external service.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 prod={**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False}
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump(prod,f,ensure_ascii=False,indent=2)
 out=ROOT/'output/gabion-retaining-wall';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'claim':claim,'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
