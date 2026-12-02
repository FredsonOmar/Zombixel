"""Reserve one distinct original bicycle-maintenance support after lockers."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='public_bicycle_repair_stand';OWNER='fountain-follow-on-bicycle-repair'
def main():
 prev=json.loads((ROOT/'output/urban-parcel-locker-bank/parent-delivery.json').read_text(encoding='utf8'));assert prev['passed'] and prev['item']['sha256']=='0d9aee9feee18ba6cf32ad1268d0421336f9283ce061635b35807dac1339a72c'
 pat=re.compile('public_bicycle_repair_stand|bicycle_repair|bike_repair|reparo de bicicletas|manutenção de bicicletas',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pat.search(p.read_text(encoding='utf8')),'Potential competing namespace: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Suporte público de manutenção de bicicletas','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/suporte_manutencao_bicicletas.glb','authorization':'Standing goal vá fazendo sem parar; sequential original static local structures without intermediate aesthetic acceptance, no external credits or engine integration','scope':'One original freestanding public bicycle maintenance pedestal: low ground foundation/footplate, single stable metal column, upper supported crosshead with two separated parallel projecting support arms and dark protective caps, small shallow attached empty tool tray with physical rim and two supported brackets. A static empty support, not a bicycle parking rack, workshop building or functional repair system. Proposed artistic envelope about 0.9 x 0.8 x 1.5 m, revisable, not engineering/ergonomics/load or bicycle compatibility certification. No bicycle, repair tools, tether cables, pump, pressure gauge, electricity, screen, logos, letters, numbers, symbols, building, terrain, people, animation, physics or gameplay. Original local Mixar/bpy script geometry with restrained analytic PBR materials, not a commercial product replica.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/public-bicycle-repair-stand';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
