"""Exclusively reserve one static open-state timber window, preserving prior exports."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/scrap-metal-pickup'
ASSET='scrap_metal_pickup'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Selected Sucata backlog: ONE representative grouped original scrap-metal VISUAL pickup prop only, THREE separate static offcuts on common authoring datum0: chamfer plate/L-angle profile/short hollow tube. One resourcegroup, not three functional items; no collection count/value/mass/recipe defined. Original local Mixar/bpy script,no services/credits/realproduct/text/logo/symbols. Plate XY8corner polygon(-.20,-.10),(0,-.10),(.02,-.08),(.02,.08),(0,.10),(-.20,.10),(-.22,.08),(-.22,-.08),extrudeZ0...006. Profile extrudeX[-.10,.12],YZ concave L polygon(.13,0),(.19,0),(.19,.006),(.136,.006),(.136,.050),(.13,.050),wallthickness.006; closed outward faces/caps,ground footprintY.13...19 bottom flange. Tube axisX[.07,.25],centerYZ(-.04,.020),outerR.020/innerR.014/24crosssides,continuous annular hollow wall/endrings not discs. Tube groundZ0;plateXmax.02vs tubeXmin.07 gap.05;profileYmin.13vs plateYmax.10 gap.03; separate nonoverlapping ground pieces,not stacked/floating. Artistbbox[-.22,.25]x[-.10,.19]x[0,.05]=.47x.29x.05m revisable. Plate/profile material neutral brown-grey(.19,.18,.155,1),metallic.65 roughness.72;tube darker(.10,.115,.11,1),metallic.7 roughness.60;analytical zeroimages. No paintedstripes/wearlabels/rustscan/ribtext. Concave L/tube must NOT use whole-convex-hull SAT;actual profiles/nominal surfaces/lumen required. Lowgroup only,no height enlargement. No mechanicalfunction/engineering/load/security/safety certification. No physics/nav/collision/animation/gameplay/lootregistration/recipe/icon/engineintegration. No person/wall/building/terrain. Existing workshopinterior cosmeticbars are reusable context,not standalone pickup; preserve without editing/reexport. STOP preserved,noGodot/regression,priorassetsimmutable. Icon/gameplay remainpending.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    scope=SCOPE
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/transfer-hose-prop/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':scope,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/transfer-hose-prop/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/scrap_metal_pickup/ownership.json','scope':scope,'authorization':AUTH,'model':'assets/environment_3d/scrap_metal_pickup/sucata_metalica.glb','output':'output/scrap-metal-pickup','protected_baseline':'output/scrap-metal-pickup/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
