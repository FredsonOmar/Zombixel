"""Reserve the next distinct drainage structure after verified granary delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='concrete_storm_drain_catch_basin';OWNER='fountain-follow-on-storm-drain'
def main():
 old=json.loads((ROOT/'output/rural-slatted-granary/parent-delivery.json').read_text());assert old['passed'] and old['item']['sha256']=='22204f1eda9768af76c6ae573e7fac9c2600f014d3c62327119db9d79b89a280'
 pattern=re.compile('concrete_storm_drain_catch_basin|catch.basin|storm.drain|boca de lobo|caixa de drenagem|caixa pluvial',re.I)
 for root,glob in [(ROOT/'ferramentas','*.json'),(ROOT/'docs','*.md')]:
  for p in root.rglob(glob):
   if any(x in p.parts for x in ('node_modules','vendor','browser-profile')):continue
   assert not pattern.search(p.read_text(encoding='utf8')),'Competing scope: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim=dict(id=ID,owner=OWNER,label='Caixa pluvial de concreto com grelha',created_utc=datetime.now(timezone.utc).isoformat(),model=f'assets/environment_3d/{ID}/caixa_pluvial_grelhada.glb',authorization='Standing continuous original local static environmental structure production, no intermediate appearance gate, no external credits or gameplay integration',scope='One original small grated concrete drainage inspection box as an isolated environmental structure. Rectangular bottom slab, four thick walls forming a visible dry recess, inset rectangular metal frame seated on a concrete inner ledge, and parallel metal grille bars supported at both ends with real open slots. Artistic envelope about 1.8 x 1.2 x 0.8 m revisable. Whole box shown without terrain, no plumbing outlet or functional water flow claimed. Floor sealed, top visibly grated, no hidden drain or underground network, no lid motion. No street/curb/terrain/water/debris/pipes/signs/text/logos/person/animation/collisions/gameplay. Original local script Mixar/bpy geometry, analytic matte mineral and dark coated metal materials. Not hydraulic capacity, accessibility, load/roadworthiness, engineering, sealing or safety certified. Distinct from existing open culvert, canal sluice, swimming pool and refuse enclosure; no copies of their geometry.')
 p=folder/'ownership.json'
 with p.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'status':'claimed_production_pending','claim':p.relative_to(ROOT).as_posix(),'human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/concrete-storm-drain-catch-basin';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for q in parent.rglob('*'):
   if q.is_file() and (parent.name!='environment_3d' or q.suffix=='.glb'):baseline[q.relative_to(ROOT).as_posix()]=hashlib.sha256(q.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');print(json.dumps(dict(id=ID,owner=OWNER,baseline_files=len(baseline),claim_readback=json.loads(p.read_text(encoding='utf8'))==claim)))
if __name__=='__main__':main()
