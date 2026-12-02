"""Acquire exclusive original parcel-locker production namespace."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='urban_parcel_locker_bank';OWNER='fountain-follow-on-parcel-lockers'
def main():
 prev=json.loads((ROOT/'output/ground-solar-panel-array/parent-delivery.json').read_text(encoding='utf8'));assert prev['passed'] and prev['item']['sha256']=='7adc193c694cd821a54ed8a6ef3e86921af82cc919798a2f563da82ded6cb376'
 pat=re.compile('urban_parcel_locker_bank|parcel_locker|armário de encomendas|armario de encomendas',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pat.search(p.read_text(encoding='utf8')),'Potential competing namespace: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Armário urbano de encomendas','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/armario_encomendas.glb','authorization':'Standing goal vá fazendo sem parar; sequential original local static structures, no intermediate aesthetic acceptance or external credits; no engine integration','scope':'One original freestanding outdoor parcel-locker bank: shallow raised plinth with supported cabinet outer frame/back/top, 3 columns of closed compartment doors in clearly different height divisions, visible narrow door gaps, small attached pulls and subtle empty cosmetic lock pads. Approximately 2.4 x 0.65 x 2.1 m artistic proposal, not user fit/ergonomic/safety/certified electrical dimensions. Three columns are one composition/design. No labels, digits, logos, letters, brand, screen/interface, QR codes, mail slot, open doors/interiors/parcels, roof/building/terrain, people, lighting, electrical system, delivery function, animation, physics or gameplay. Original script-authored local Mixar/bpy geometry with muted analytic materials or appropriate existing maps; not a branded product reconstruction.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/urban-parcel-locker-bank';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
