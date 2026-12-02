"""Exclusive next distinct funerary environmental structure reservation."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='cemetery_stone_chest_tomb';OWNER='fountain-follow-on-stone-tomb'
def main():
 old=json.loads((ROOT/'output/louvered-weather-instrument-shelter/parent-delivery.json').read_text());assert old['passed'] and old['item']['sha256']=='42f316680c5bcf4c6220d11f9b9da7b6449ab12a006dd713413767c7b0cfcd78'
 pattern=re.compile('cemetery_stone_chest_tomb|stone.chest.tomb|sarcóf|sarcoph|túmulo|tumulo|mausol',re.I)
 for root,glob in [(ROOT/'ferramentas','*.json'),(ROOT/'docs','*.md')]:
  for p in root.rglob(glob):
   if any(x in p.parts for x in ('node_modules','vendor','browser-profile')):continue
   assert not pattern.search(p.read_text(encoding='utf8')),'Competing scope: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim=dict(id=ID,owner=OWNER,label='Túmulo elevado de pedra',created_utc=datetime.now(timezone.utc).isoformat(),model=f'assets/environment_3d/{ID}/tumulo_pedra_elevado.glb',authorization='Standing continuous original local static environmental structures, no intermediate aesthetic gate, no credits or gameplay integration',scope='One original raised chest-shaped stone tomb environmental structure. Grounded broad low plinth, smaller stepped base, rectangular masonry chest with shallow exterior panel recesses on both long sides and one end, thick closed stone cover with beveled perimeter, and a separate plain upright head slab rigidly seated at rear on the shared plinth. One static exterior, no human remains, coffin, interior chamber or opening promised: recesses decorative and closed, body may be solid. Artistic envelope about 2.5 x 1.35 x 1.55 m revisable. Muted warm-gray mineral analytic material or suitable verified existing stone maps. No carved names, dates, writing, numerals, religious symbols, logos, ornaments, candles, flowers, fence, landscape, person, bones, animation, physics, collisions or gameplay. Original local script Mixar/bpy geometry, no specific historic monument or commercial product replica. Distinct from existing cemetery columbarium, chapel, obelisk and fountain. Not funerary construction, structural/load, watertightness, safety, historical or engineering certification.')
 p=folder/'ownership.json'
 with p.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(p.read_text(encoding='utf8'))==claim
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump({**claim,'status':'claimed_production_pending','claim':p.relative_to(ROOT).as_posix(),'human_appearance_approved':False,'engine_integration':False},f,ensure_ascii=False,indent=2)
 out=ROOT/'output/cemetery-stone-chest-tomb';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for q in parent.rglob('*'):
   if q.is_file() and (parent.name!='environment_3d' or q.suffix=='.glb'):baseline[q.relative_to(ROOT).as_posix()]=hashlib.sha256(q.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8');print(json.dumps(dict(id=ID,owner=OWNER,baseline_files=len(baseline),claim_readback=json.loads(p.read_text(encoding='utf8'))==claim)))
if __name__=='__main__':main()
