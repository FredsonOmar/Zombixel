"""Reserve one original fictional rare-cure vial visual, no actual medical claims."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/rare-cure-vial'
ASSET='rare_cure_vial'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Backlog Dose rara de cura da infeccao: ONE original fictional SEALED OPAQUE vial/canister VISUAL ONLY, no real medicine identity/contents/efficacy/use/dosage/sterility/safety. Distinct from common cream carton. Local scripted Mixar/bpy,0externalservices/credits. Exactly3 coaxial closed outward-oriented parts,artistZup,24sides angle=2*pi*j/24,XYcenter(0,0): body_shoulder one closed mesh ringprofiles(z=0,r=.022),(z=.054,r=.022),(z=.068,r=.012),bothcapsfilled; neck closed cylinder r=.012 z[.068,.076]; cap closed cylinder r=.016 z[.076,.091]. Triangulate outwardflatfaces,body shoulder truly sloped,not a stack of boxes. Neckbottom full24gondisk contacts samebodytop24gon planeZ.068,area=24*.012^2*sin(2*pi/24)/2. Capbottom centered overhang relative to neck permitted nominally; required supportedpatch is NECKTOP24gondisk atZ.076 samearea,not entirecapunderside. No interpenetrationvolumes or exteriorcoplanarity; opposingfacecontacts allowed. Bodybottom wholepolygon datumZ0;bodybbox.044x.044x.091m ARTISTICREVISABLE not actualusablevolumeorlength. Materials3analyticalzeroimages: body_shoulder Matte teal analytical base(.13,.34,.32,1),metallic0roughness.52;neck Neutral collar analytical(.60,.63,.58,1),metallic0roughness.70;cap Warm cap analytical(.42,.23,.08,1),metallic0roughness.62. Entirevialopaque no transparentglass/liquid/needle/tubing/decals/crosses/text/numbers/logos/symbols/marks/stripes. No ribbing or unrequested parts. Closed exterior shell not hollow storage or usable instrument;fictional cure is gamecontext only. Not 3inventoryitems,not firstaidkit/commonmedicinecarton. Independent nominalfrusta/caps/winding/contactfixedpolygons/datums to be validated,parent owns QA. Learned exportprecision optional process-local io_scene_gltf2.blender.exp.primitive_extract.ROUNDING_DIGIT=7 tryfinally only,never installedfiles,track in builderrecipe;actualtangents audited notblindflipped. No icon/lootassociation/recipe/medicalanimation/gameplay/Godot/collision/nav/physics/LODs/engineintegration. Priorassets/scripts/STOP/handoff/journal immutable;humanaestheticpending.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy without intermediate approval; no aesthetic acceptance or external credits/gameplay/engine permission.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/common-medical-carton/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/common-medical-carton/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/rare_cure_vial/ownership.json','scope':SCOPE,'authorization':AUTH,'model':'assets/environment_3d/rare_cure_vial/frasco_cura_rara.glb','output':'output/rare-cure-vial','protected_baseline':'output/rare-cure-vial/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
