"""Exclusive next-structure reservation after verified gabion delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2]
ID='urban_phone_booth';OWNER='fountain-follow-on-phone-booth'
def main():
 previous=json.loads((ROOT/'output/gabion-retaining-wall/parent-delivery.json').read_text(encoding='utf8'));assert previous['passed']
 assert previous['item']['sha256']=='9507ddf575a0df69d9c506cece80abdd95abb2050e577328a7842fcec4a74f62'
 pat=re.compile(r'urban_phone_booth|telephone_booth|phone_booth|cabine telef[oô]nica',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pat.search(p.read_text(encoding='utf8')),'Possible competing reservation: '+str(p)
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Cabine telefônica urbana','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/cabine_telefonica.glb','authorization':'Standing user goal vá fazendo sem parar; original static structures one at a time, no intermediate visual approval; no engine integration or external credits','scope':'One original compact walk-in telephone booth with open front (no moving door): narrow supported base, four slim metal corner posts, thick closed flat canopy/fascia, two side glazing panels in actual frames, rear lower opaque panel and framed upper glazing, one cosmetic public phone attached to rear panel with handset, small neutral unmarked buttons and short supported coiled/draped cord. No lettering/logos/numbers/symbols, no real brand/model, no damaged/open-state variants beyond the single open-front composition. Approximate artistic envelope 1.05 x 1.05 x 2.35 m, not user fit limit or accessibility/engineering claim. No people, street/terrain, power/network, phone interaction, animation or gameplay. Glass explicitly alpha-blended if used, not claimed physically refractive. Local Mixar/bpy script geometry, analytic finishes or existing verified maps, no paid external generation. Distinct from bus shelter, guardhouse and newsstand.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 production={**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False}
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump(production,f,ensure_ascii=False,indent=2)
 out=ROOT/'output/urban-phone-booth';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'scope':claim['scope'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
