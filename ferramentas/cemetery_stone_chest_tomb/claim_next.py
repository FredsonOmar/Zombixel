"""Exclusive next distinct elevated dry irrigation flume reservation."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='elevated_irrigation_flume';OWNER='fountain-follow-on-irrigation-flume'
def main():
 old=json.loads((ROOT/'output/cemetery-stone-chest-tomb/parent-delivery.json').read_text());assert old['passed'] and old['item']['sha256']=='fa9b5a6f6c68c77ab01c1d55f5ac93560365e5a22acedab02510dee1133be184'
 pattern=re.compile('elevated_irrigation_flume|irrigation.flume|canaleta elevada|aqueduto|aqueduct',re.I)
 for root,glob in [(ROOT/'ferramentas','*.json'),(ROOT/'docs','*.md')]:
  for p in root.rglob(glob):
   if any(x in p.parts for x in ('node_modules','vendor','browser-profile')):continue
   assert not pattern.search(p.read_text(encoding='utf8')),'Competing scope: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim=dict(id=ID,owner=OWNER,label='Canaleta elevada de irrigação seca',created_utc=datetime.now(timezone.utc).isoformat(),model=f'assets/environment_3d/{ID}/canaleta_irrigacao_elevada.glb',authorization='Standing continuous original local static environmental structures; no intermediate aesthetic gate, credits or gameplay integration',scope='One original short elevated open-top irrigation flume environmental structure: three grounded transverse mineral footings, paired square piers and supported crossheads at three stations, continuous narrow thick channel floor spanning supports, two raised side walls forming an open U trough, open longitudinal ends without dam/pipe/sluice. Optional clearly expressed construction seams only where geometry actually divided and connected, not extra variants. Artistic envelope about 5.0 x 1.5 x 2.2 m revisable. Matte warm-gray concrete analytic materials, no water, sediment or textures required. Distinct from existing ground culvert, canal sluice, stepped spillway, pipe rack and pedestrian bridge; no walkway or access stairs. No terrain, landscape, water, hydraulic simulation, hidden pipe network, pump, gate, text, markings, logos, people, animation, collisions or gameplay. Original local Mixar/bpy script-authored geometry; not an actual engineering design or replica. No hydraulic capacity, slope/flow, structural span/load, watertightness, accessibility, safety or engineering certification.')
 p=folder/'ownership.json'
 with p.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'status':'claimed_production_pending','claim':p.relative_to(ROOT).as_posix(),'human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/elevated-irrigation-flume';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for q in parent.rglob('*'):
   if q.is_file() and (parent.name!='environment_3d' or q.suffix=='.glb'):baseline[q.relative_to(ROOT).as_posix()]=hashlib.sha256(q.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');print(json.dumps(dict(id=ID,owner=OWNER,baseline_files=len(baseline),claim_readback=json.loads(p.read_text(encoding='utf8'))==claim)))
if __name__=='__main__':main()
