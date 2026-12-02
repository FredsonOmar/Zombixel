"""Exclusively reserve one static open-state timber window, preserving prior exports."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/portable-fuel-container'
ASSET='portable_fuel_container'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Selected Combustível do veículo visual asset: ONE original fictional generic closed portable fuel-container PROP ONLY, no realproduct clone/brand/liter capacity/contents/use instructions. Local Mixar/bpy geometry6parts:closed chamfered octagonalbody,2handleposts,handlebridge,closedroundneck,closedroundlid. ArtistZup nominalbodyfootprint8points in XY[-.16,.16]x[-.11,.11] corners chamfer.025: (-.135,-.11),(.135,-.11),(.16,-.085),(.16,.085),(.135,.11),(-.135,.11),(-.16,.085),(-.16,-.085);bodyextrudez0...42. Handlepostleftx[-.0825,-.0575],right[.0575,.0825],bothy[-.018,.018],z[.42,.49]. Handlebridge x[-.0825,.0825],y[-.018,.018],z[.49,.515];twoendpatches .025*.036. Handlethroughopeningx[-.0575,.0575],z[.42,.49],throughY,no centerfiller. Neckvertical32sidedcylindercenter(.10,-.065),radius.035,z[.42,.445];lidradius.039,z[.445,.465],samecenter32sides closed. Circlecapfootprintcompletelywithinoctagonalbody andclearhandlepostXY:capYmax-.026 belowpostYmin-.018. Body0.32x.22x.42;assembly0.32x.22x.515artistrevisable,not capacity/real dimensions certification. Allpiececontactspositivearea:handlepostsbody2/bridgeposts2/neckbody1/lidneck1,6requiredinterfaces. No ribbedX emblem/seamtext/markings/labels/symbols/nozzle/spout/hoses/liquid/cansystem/human/terrain/scene/animation/navigation/collision/physics/gameplay/simulation/storage/fire/security/safetycertification. Analytical matte original subdued teal bodyhandle (.13,.22,.22,1) metallic0 roughness.62; dark closure (.08,.08,.075,1) metallic.25 roughness.50, zero texturemaps intentional. Original genericshape not engineering/storage/use instructions. No services/credits; no Godot/regression STOPpreserved,previousmodelsimmutable. Authored geometry byscript not GUI. Single closed static state; icon andgameplay remainpending.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    scope=SCOPE
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/timber-open-door-insert/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':scope,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/timber-open-door-insert/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/portable_fuel_container/ownership.json','scope':scope,'authorization':AUTH,'model':'assets/environment_3d/portable_fuel_container/galao_portatil.glb','output':'output/portable-fuel-container','protected_baseline':'output/portable-fuel-container/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
