"""Exclusive claim of one distinct next structure after verified watermill delivery."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
ROOT=Path(__file__).resolve().parents[2]
ID='freight_storage_container'
OWNER='fountain-follow-on-freight-container'

def main():
    delivery=json.loads((ROOT/'output/rural-watermill/parent-delivery.json').read_text(encoding='utf8'))
    assert delivery['passed'] and delivery['item']['sha256']=='302f6fdb946ac5cea109d2a6955b9537ea906f2e0845c062fb50a15531098914'
    folder=ROOT/'ferramentas'/ID
    folder.mkdir(exist_ok=False)
    scope='One original generic closed corrugated freight/storage container exterior: continuous closed floor, two long ribbed side walls, closed back wall, thick slightly crowned/ribbed roof with sealed perimeter, corner posts/blocks and lower rails, two CLOSED end door leaves with recessed rectangular panels and visible hinges/locking bars supported on brackets. No logos/text/codes/numbers, no specific commercial brand or ISO compliance claim, no open/interior/damage variants, no cargo, truck/crane/terrain, animation/physics/storage/gameplay. Agent-proposed approximate art envelope 6 x 2.4 x 2.6 m, not an engineering requirement. Distinct from hospital loot containers, garages, cabin and workshop. Local Mixar/bpy script geometry and existing appropriate metal PBR or restrained analytic painted steel, no external generation credits.'
    claim={'id':ID,'owner':OWNER,'label':'Contêiner metálico de carga','created_utc':datetime.now(timezone.utc).isoformat(),'model':f'assets/environment_3d/{ID}/conteiner_carga.glb','authorization':'Standing user goal vá fazendo sem parar; sequential independent structures without intermediate appearance approval; no engine integration or external credits','scope':scope}
    claim_path=folder/'ownership.json'
    with claim_path.open('x',encoding='utf8') as f:json.dump(claim,f,ensure_ascii=False,indent=2)
    assert json.loads(claim_path.read_text(encoding='utf8'))==claim
    production={**claim,'claim':claim_path.relative_to(ROOT).as_posix(),'status':'claimed_production_pending','human_appearance_approved':False,'engine_integration':False}
    with (folder/'production.json').open('x',encoding='utf8') as f:json.dump(production,f,ensure_ascii=False,indent=2)
    out=ROOT/'output/freight-storage-container';out.mkdir(exist_ok=False)
    protected={}
    for parent in [ROOT/'scripts',ROOT/'scenes',ROOT/'assets/environment_3d',ROOT/'ferramentas/catalog_ui']:
        for p in parent.rglob('*'):
            if p.is_file() and (parent.name!='environment_3d' or p.suffix=='.glb'):
                protected[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    for rel in ['project.godot','ferramentas/review_glock19.py']:
        p=ROOT/rel;protected[rel]=hashlib.sha256(p.read_bytes()).hexdigest()
    (out/'protected-baseline.json').write_text(json.dumps(protected,indent=2),encoding='utf8')
    print(json.dumps({'claim':claim,'baseline_files':len(protected)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
