"""Exclusive next distinct structure reservation after pool delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='outdoor_bouldering_wall';OWNER='fountain-follow-on-bouldering-wall'
def main():
 previous=json.loads((ROOT/'output/community-empty-swimming-pool/parent-delivery.json').read_text(encoding='utf8'));assert previous['passed'] and previous['item']['sha256']=='5899a966830e428bfa36f22d00e67cdb6ef181dc85f4a8f2f246419ec9511dd3'
 pattern=re.compile('outdoor_bouldering_wall|climbing_wall|parede de escalada|muro de escalada',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pattern.search(p.read_text(encoding='utf8')),'Potential competing reservation: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Parede externa de escalada baixa','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/parede_escalada_baixa.glb','authorization':'Standing goal vá fazendo sem parar; continuous sequential original local static structures without intermediate appearance gate; no external credits or gameplay integration','scope':'One original freestanding low bouldering-wall environmental structure: two grounded wide transverse foundation feet, supported upright metal frame with rear bracing, two thick vertical adjacent opaque panels and a restrained arrangement of visibly projecting faceted climbing holds attached to their front faces. One design/static state, artistic envelope approximately 3.4 x 1.8 x 2.7 m, revisable, not certified playground/climbing equipment, structural/load/safety or route design. Rear bracing and panel thickness visible. No climber, ropes, harness, floor mat, landscape, building, signage, letters/digits/logos, lighting, physics, animation, climbing interaction or gameplay. Original local script-authored Mixar/bpy geometry and analytic materials or appropriate verified existing maps, not a commercial product recreation.'}
 p=folder/'ownership.json'
 with p.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'claim':p.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/outdoor-bouldering-wall';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for q in parent.rglob('*'):
   if q.is_file() and (parent.name!='environment_3d' or q.suffix=='.glb'):baseline[q.relative_to(ROOT).as_posix()]=hashlib.sha256(q.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');print(json.dumps({'id':ID,'owner':OWNER,'baseline_files':len(baseline)},indent=2))
if __name__=='__main__':main()
