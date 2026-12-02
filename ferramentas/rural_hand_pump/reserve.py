"""Reserve a distinct original static environmental prop under continuous scope."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/rural-hand-pump';ASSET='rural_hand_pump';OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='One original static rural hand-pump VISUALprop on a mineral plinth: polygonal vertical cast-looking body/flange, shoulder/pivot, long horizontal side lever with separate grip, short side spout and closed downward tip. Artistic shape/dimensions, no exact manufacturer/reference/species. Solid cosmetic representations, no internal fluid passage, moving mechanism, pressure/water/electricity/health/engineering/capacity/safety claim. No well/shed/terrain/person/text/logo/symbol/animation/collision/Godot/gameplay. Separate from prior covered well/windpump/drinkingfountain; do not change those. Local script Mixar/bpy, analytical materials, no services or credits. Human appearance pending; preserve STOP/handoff/journal and existing resources.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    if not Path('C:/Projects/regression-automation/state/STOP').is_file():raise RuntimeError('Preserve existing STOP')
    if (HERE/'ownership.json').exists() or (HERE/'production.json').exists() or OUT.exists() or (ROOT/'assets/environment_3d'/ASSET).exists():raise FileExistsError('Asset already owned or populated')
    for p in (ROOT/'ferramentas').glob('**/*.json'):
        if p.name not in ('ownership.json','production.json') and not any(w in p.name.lower() for w in ('manifest','batch','queue','sequence')):continue
        if ASSET in p.read_text(encoding='utf8',errors='replace'):raise RuntimeError('Existing reservation '+str(p))
    previous=ROOT/'output/harvested-fiber-tuft/refinement-03b/delivery-independent-supplement.json'
    d=json.loads(previous.read_text(encoding='utf8'))
    if sha(ROOT/d['model'])!=d['sha256']:raise RuntimeError('Previous delivery changed')
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':'Continuous faça sem parar; local original environmental assets, no intermediate approval pause and no retrospective human approval or engine integration.'}
    write(HERE/'ownership.json',claim)
    if json.loads((HERE/'ownership.json').read_text(encoding='utf8'))!=claim:raise RuntimeError('Claim write mismatch')
    OUT.mkdir(exist_ok=False);paths=set()
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.import','.md'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};write(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/rural_hand_pump/ownership.json','scope':SCOPE,'authorization':claim['authorization'],'model':'assets/environment_3d/rural_hand_pump/bomba_manual_rural.glb','output':'output/rural-hand-pump','baseline_files':len(baseline),'human_approval':'pending','engine_gameplay_integration':'not_authorized','previous_delivery':'output/harvested-fiber-tuft/refinement-03b/delivery-independent-supplement.json'}
    write(HERE/'production.json',production)
    if json.loads((HERE/'production.json').read_text(encoding='utf8'))!=production:raise RuntimeError('Production write mismatch')
    print('CLAIM VERIFIED',ASSET,'token [REDACTED] baseline',len(baseline),'files')
if __name__=='__main__':main()
