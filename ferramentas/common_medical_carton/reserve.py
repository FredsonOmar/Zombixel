"""Reserve one non-branded common-medical-supply carton visual, not medical use."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/common-medical-carton'
ASSET='common_medical_carton'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Backlog Suprimento medico comum ONLY: ONE original static closed generic small supply carton visual prop, not rare cure/firstaidkit/syringe or actual medicine/use instructions. Local scripted Mixar/bpy, no external services/credits/realproduct. Exactly3 closed outward oriented axisaligned boxes artistZup: body x[-.060,.060] y[-.0225,.0225] z[0,.075]; inset top closure flap x[-.058,.058] y[-.0215,.0215] z[.075,.0762]; plain solid mutedblue identifying panel x[-.052,-.034] y[-.0229,-.0225] z[.010,.065]. Flap has full bottom footprint supported atZ.075 by bodytop with positivearea .116*.043; panel rearY-.0225 fullyattached bodyfront with area .018*.055. No overlapvolumes or coincident exterior surfaces; opposite-face mounting contacts allowed. Body grounded entirefootprint atZ0. Exact nominalbbox .120x.0454x.0762m ARTISTICREVISABLE not actualmanufacturecapacitydosage. Mainbody/flap analytical matte warmoffwhite(.72,.69,.61,1),metallic0roughness.88;panel matte mutedblue(.12,.25,.28,1),metallic0roughness.88; two materials0images. Bluepanel contains NO text/numbers/pictogram/logos/crosses/symbols/barcodes,only uniformcolor; no strips elsewhere. No paper scan/pretend license, no photographic sources. Generic carton with raised inset lid seam, no wrapper/contents/pills/bottle/blister/medical device visible. Exactly one item visual,not 3gameitems. Independentcompleteboxcontours/contactplanarpatch/datums/materialroles to be validated by parent,not AABB alone. No medical efficacy/sterility/contents/identification/engineering/handling/safety certification or instructions. Scope conveys game supply packaging only; icon/loot/inventory/gameplay/Godotintegration/Humanappearance remainpending. Do not modify existing generic procedural cylinderloot scripts/isometric_world_3d.gd or hospital props; preserve them. Cartography map/paper/pencil/pen already authored procedurally scripts/cartography_props.gd and skipped instead of duplicating. No animation/physics/nav/collision/Godot/regression/paidcredits. STOP/handoff/journal preserved, priorresourcesimmutable.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy without intermediate approval; no aesthetic acceptance or external credits/gameplay/engine permission.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/coiled-rope-prop/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/coiled-rope-prop/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/common_medical_carton/ownership.json','scope':SCOPE,'authorization':AUTH,'model':'assets/environment_3d/common_medical_carton/caixa_suprimento_comum.glb','output':'output/common-medical-carton','protected_baseline':'output/common-medical-carton/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
