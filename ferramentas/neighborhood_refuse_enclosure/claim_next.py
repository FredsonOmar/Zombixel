"""Reserve one independent outdoor volleyball court after verified refuse enclosure."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[2]
ID='outdoor_volleyball_court';OWNER='fountain-follow-on-volleyball-court'
def main():
 previous=json.loads((ROOT/'output/neighborhood-refuse-enclosure/parent-delivery.json').read_text(encoding='utf8'))
 assert previous['passed'] and previous['item']['sha256']=='acd571699ff4f1699169b5dd83a4f549b1f88d703198bb06889198b4ddc4a56a'
 pat=re.compile('outdoor_volleyball_court|volleyball|quadra de vôlei|quadra de volei',re.I)
 for p in (ROOT/'ferramentas').rglob('*.json'):
  if any(n in p.parts for n in ('node_modules','browser-profile','vendor')):continue
  assert not pat.search(p.read_text(encoding='utf8')),'Potential competing reservation: '+str(p)
 assert not (ROOT/'assets/environment_3d'/ID).exists()
 folder=ROOT/'ferramentas'/ID;folder.mkdir(exist_ok=False)
 claim={'id':ID,'owner':OWNER,'label':'Quadra externa de vôlei','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/quadra_volei.glb','authorization':'Standing goal vá fazendo sem parar; sequential original static structures, no intermediate aesthetic gate, no engine integration or external credits','scope':'One original outdoor volleyball court composition: shallow rectangular mineral sports slab with muted surface and geometric boundary, center and two attack lines, two freestanding net posts on supported footplates and a clearly perforated static rectangular net with thicker top/bottom tapes and short end attachments. Artistic proposed playing rectangle 18 x 9 m within roughly 22 x 13 m slab; dimensions and net height are artistic, not federation or safety certification. No basketball hoops, spectator seating, fencing, shelter, people, ball, scoreboard, numbers, text, logos, terrain, lighting, referee stand, physics, cloth simulation, animation, gameplay or functional sport. Local original Mixar/bpy script geometry, analytic or existing verified materials, no generators or service credits.'}
 path=folder/'ownership.json'
 with path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
 assert json.loads(path.read_text(encoding='utf8'))==claim
 prod={**claim,'claim':path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False}
 with (folder/'production.json').open('x',encoding='utf8') as f:json.dump(prod,f,ensure_ascii=False,indent=2)
 out=ROOT/'output/outdoor-volleyball-court';out.mkdir(exist_ok=False);baseline={}
 for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
  for p in parent.rglob('*'):
   if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):baseline[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 for rel in ('project.godot','ferramentas/review_glock19.py'):baseline[rel]=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
 (out/'protected-baseline.json').write_text(json.dumps(baseline,indent=2),encoding='utf8')
 print(json.dumps({'id':ID,'owner':OWNER,'model':claim['model'],'baseline_files':len(baseline)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
