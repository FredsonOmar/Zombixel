"""Reserve one additional road-kit state without touching original kit assets."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/urban-sidewalk-curb-ramp';ID='urban_sidewalk_curb_ramp';OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='One original static10x10m straight-street module with two opposed central sidewalk curb depressions, completing backlog Calçada e meio-fio ramps. Preserve actual existing urban_street_kit fourGLBs/materials/derivedmaps/sources; same artistic mouths X+-5, road6m,sidewalk1.8m,curb.2m,height.15m,base.08m. Depress curb at central X+-1m to roadwayZ.08,flare to intact shoulders byX+-1.5m,back transition to full pavement byabsY4.5; no crosswalk paint/tactile paving/people/traffic/drains/collision/world/gameplay. Reuse existing PBR maps without external downloads/credits. No accessibility/road/hydraulic/engineering/safety certification; human approval and engine integration pending. New independent namespace only; STOP/handoff/journal unchanged.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    if not Path('C:/Projects/regression-automation/state/STOP').is_file():raise RuntimeError('STOP missing')
    if OUT.exists() or (ROOT/'assets/environment_3d'/ID).exists() or (HERE/'ownership.json').exists():raise FileExistsError('Namespace occupied')
    for p in (ROOT/'ferramentas').glob('**/*.json'):
        if p.name not in ('ownership.json','production.json') and not any(w in p.name.lower() for w in ('manifest','queue','batch','sequence')):continue
        if ID in p.read_text(encoding='utf8',errors='replace'):raise RuntimeError('Existing target reservation')
    last=json.loads((ROOT/'output/rural-hand-pump/delivery.json').read_text(encoding='utf8'))
    if sha(ROOT/last['model'])!=last['sha256']:raise RuntimeError('Previous unit changed')
    claim={'asset_id':ID,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':'Standing continuous faça sem parar; one additional local road module, no intermediate approval question or retrospective approval.'}
    write(HERE/'ownership.json',claim)
    if json.loads((HERE/'ownership.json').read_text(encoding='utf8'))!=claim:raise RuntimeError('Claim readback mismatch')
    OUT.mkdir(exist_ok=False);paths=set()
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.import','.md'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md','ferramentas/urban_street_kit/build.py','ferramentas/urban_street_kit/derive.py','docs/main/URBAN_STREET_KIT_PRODUCTION.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};write(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ID,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/urban_sidewalk_curb_ramp/ownership.json','scope':SCOPE,'model':'assets/environment_3d/urban_sidewalk_curb_ramp/rua_com_rebaixos.glb','output':'output/urban-sidewalk-curb-ramp','human_approval':'pending','engine_gameplay_integration':'not_authorized','baseline_files':len(baseline)}
    write(HERE/'production.json',production)
    if json.loads((HERE/'production.json').read_text(encoding='utf8'))!=production:raise RuntimeError('Production readback mismatch')
    print('CLAIM VERIFIED',ID,'token [REDACTED] baseline',len(baseline),'files')
if __name__=='__main__':main()
