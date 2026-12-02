"""Reserve an original empty community-pool shell, separate from other owners."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='community_empty_swimming_pool';OWNER='fountain-follow-on-community-pool'
def main():
 previous=json.loads((ROOT/'output/public-bicycle-repair-stand/parent-delivery.json').read_text(encoding='utf8'));assert previous['passed'] and previous['item']['sha256']=='eba1956abf1ed41c99071e8e036c1cb883d462434cadbcae5df8a484e68d997f'
 pattern=re.compile('community_empty_swimming_pool|swimming_pool|pool_basin|piscina comunitária|piscina comunitaria',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pattern.search(p.read_text(encoding='utf8')),'Potential competing namespace: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Piscina comunitária vazia','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/piscina_comunitaria_vazia.glb','authorization':'Standing goal vá fazendo sem parar; sequential local original static structures without intermediate appearance approval, no external generation or credits and no gameplay integration','scope':'One original empty rectangular community swimming-pool shell as a standalone section/assembly: thick closed floor and four supported walls, continuous wide coping border with nonoverlapping corners, visibly lowered light mineral/blue-grey interior and three broad internal entry steps at one short end. Proposed artistic outer envelope roughly 9 x 5 x 1.4 m, revisable, not a swimming/federation/safety/accessibility/engineering certification. One design/empty state, not variants. Exterior side walls visible because terrain is deliberately absent; no invented excavation/landscape integration. Not an animal water trough, fountain, sandbox, washhouse or basin accessory. No water/simulation, ladders/handrails, drains/plumbing/pump, fence/building/changing room, terrain/people/toys/furniture/lights/text/digits/logos/animation/physics/collision/gameplay. Original local script-authored Mixar/bpy geometry, suitable existing verified mineral maps or analytic finishes, no real-product reconstruction or paid external service.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/community-empty-swimming-pool';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
