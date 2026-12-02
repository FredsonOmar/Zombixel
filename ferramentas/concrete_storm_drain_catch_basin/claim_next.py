"""Exclusive next environmental structure claim after verified catch-basin delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='louvered_weather_instrument_shelter';OWNER='fountain-follow-on-louvered-shelter'
def main():
 old=json.loads((ROOT/'output/concrete-storm-drain-catch-basin/parent-delivery.json').read_text());assert old['passed'] and old['item']['sha256']=='2fb7ce9d6ac6bf507cae6923fc32d4f93b6e2e02cc148b6bf66e5a0b83a8467b'
 pattern=re.compile('louvered_weather_instrument_shelter|meteorológ|meteorolog|weather.station|louvered.weather|Stevenson',re.I)
 for root,glob in [(ROOT/'ferramentas','*.json'),(ROOT/'docs','*.md')]:
  for p in root.rglob(glob):
   if any(x in p.parts for x in ('node_modules','vendor','browser-profile')):continue
   assert not pattern.search(p.read_text(encoding='utf8')),'Competing target: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim=dict(id=ID,owner=OWNER,label='Abrigo de instrumentos com venezianas',created_utc=datetime.now(timezone.utc).isoformat(),model=f'assets/environment_3d/{ID}/abrigo_instrumentos_venezianas.glb',authorization='Standing continuous original local environmental structure production, no intermediate aesthetic gate, no external credits or gameplay integration',scope='One small original raised louvered instrument shelter as a static environmental structure. Four grounded mineral footings, four short legs and supporting crossmembers, raised box floor, four corner posts and upper rails, three fixed louvered sides and one closed louvered front door, simple thick single-slope roof with visibly supported eaves. Pale matte painted timber or coated mineral-like panels, dark neutral roof and mineral feet, all analytic materials. Artistic envelope about 1.2 x 0.95 x 1.8 m revisable. Empty internal compartment without instruments; no functioning doors, handles optional cosmetic only. Louvers are real angled solids with open slots, not flat striped textures. No ladder, platform, sensor, thermometer, cables, power, antenna, labels, digits, symbols, logos, terrain, person, weather simulation, animation, collision or gameplay. Original local Mixar/bpy script-authored geometry, not a specific commercial or historic instrument enclosure replica. No meteorological calibration, ventilation, thermal performance, weatherproofing, load, engineering, safety or scientific-standard certification. Distinct from tall telecom/utility towers, solid electrical cabin, slatted rural granary and animal cage.')
 p=folder/'ownership.json'
 with p.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'status':'claimed_production_pending','claim':p.relative_to(ROOT).as_posix(),'human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/louvered-weather-instrument-shelter';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for q in parent.rglob('*'):
   if q.is_file() and (parent.name!='environment_3d' or q.suffix=='.glb'):baseline[q.relative_to(ROOT).as_posix()]=hashlib.sha256(q.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');print(json.dumps(dict(id=ID,owner=OWNER,baseline_files=len(baseline),claim_readback=json.loads(p.read_text(encoding='utf8'))==claim)))
if __name__=='__main__':main()
