"""Claim a distinct original ground solar-panel support after court delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='ground_solar_panel_array';OWNER='fountain-follow-on-solar-array'
def main():
 prev=json.loads((ROOT/'output/outdoor-volleyball-court/parent-delivery.json').read_text(encoding='utf8'))
 assert prev['passed'] and prev['item']['sha256']=='bb21a9b89f15c875c544f6750ec46f7e7b9571b786f00e9bbaf1fc5730ccf881'
 pat=re.compile('ground_solar_panel_array|solar_array|photovoltaic|painel solar|painéis solares|fotovoltaic',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pat.search(p.read_text(encoding='utf8')),'Potential competing reservation: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Conjunto solar em cavalete de solo','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/paineis_solares_solo.glb','authorization':'Standing goal vá fazendo sem parar; sequential original local static structure production, no aesthetic acceptance, engine integration or external credits','scope':'One original ground-mounted solar-panel rack composition, four adjacent tilted rectangular framed panels in one row, dark blue/graphite segmented cell pattern, visible metal support rails and unequal-height legs with baseplates/foundations and supported bracing. One static design, not four independent designs. Proposed artistic envelope roughly 5 x 2.2 x 1.8 m, revisable and not physical solar output, load, installation or electrical certification. Open underside, no roof/building/fence/terrain, batteries/inverter/electrical boxes/cables/working energy system, people/text/numbers/logos/branding/animation/physics/gameplay. Original local Mixar/bpy script-authored geometry, analytic PBR or existing verified maps, not a commercial product reconstruction or external generation.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/ground-solar-panel-array';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
