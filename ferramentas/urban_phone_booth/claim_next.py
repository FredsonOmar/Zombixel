"""Reserve one independent neighborhood waste enclosure after booth delivery."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2];ID='neighborhood_refuse_enclosure';OWNER='fountain-follow-on-refuse-enclosure'
def main():
 previous=json.loads((ROOT/'output/urban-phone-booth/parent-delivery.json').read_text(encoding='utf8'));assert previous['passed'] and previous['item']['sha256']=='e24dd4fb70bf3bab99b3a9abab70cb0d8c2e97b89601cdc7463dd32d588a14fe'
 pat=re.compile('neighborhood_refuse_enclosure|refuse_enclosure|waste_collection_enclosure|recinto de coleta de resíduos',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pat.search(p.read_text(encoding='utf8')),'Potential competing namespace: '+str(p)
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Recinto de coleta de resíduos','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/recinto_residuos.glb','authorization':'Standing goal vá fazendo sem parar; sequential original static structures without intermediate appearance gate; no gameplay integration or external credits','scope':'One original small roofless neighborhood waste collection enclosure: shallow paved pad, opaque back wall and two short side returns with thick coping, open front without gate, three distinct freestanding rectangular closed lidded waste bins with visible supported handles and small base feet. Restrained mineral wall and muted neutral metal/plastic-like finishes; no trash contents, recycling symbols, text, logos, numbers, brand or real product reconstruction. Approximate artistic footprint 3.0 x 1.6 m, low walls about 1.3 m, not user fit dimensions or sanitation/engineering certification. Not the hospital clinical-bin item or industrial raw-material storage bays; the enclosure and three closed outdoor bins are one composition. No terrain, people, trucks, functional waste collection, opening/physics/animation, rainwater/utility networks or gameplay. Local Mixar/bpy script geometry with existing appropriate PBR maps or analytic finishes, no external generation service.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 prod={**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False}
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump(prod,f,ensure_ascii=False,indent=2)
 out=ROOT/'output/neighborhood-refuse-enclosure';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'scope':claim['scope'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
