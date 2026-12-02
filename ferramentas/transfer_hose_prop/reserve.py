"""Exclusively reserve one static open-state timber window, preserving prior exports."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/transfer-hose-prop'
ASSET='transfer_hose_prop'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Selected Transferência de combustível entre carros model visualonly: ONE original generic fictional loose flexible tube/hose in static U pose on datum. No pump/bulb/nozzle/connector/clamp/liquid/vehicle/mouth/useinstructions/simulation. Onecontinuousannularhollowtube shell, twoopenends with annularendrings, notsolidcord/notcappedlumen. ArtistZup centerline XY:initialpoint(.20,-.40,.012),then arcpoints(.20*cos(theta),.20*sin(theta),.012) theta0..pi48equalintervals49points,thenfinal(-.20,-.40,.012);total51rings50intervals. Tangentsinitial(0,1,0),arc(-sin(theta),cos(theta),0),final(0,-1,0). Ringframe b=(0,0,1),n=cross(tangent,b);position center+radius*(cos(phi)*b+sin(phi)*n),phi0..2pi16equalangles. Outer radius.012/inner.008. Bothsurfacescontinuousbetweenrings andannularcapsatends, innernormalsinwardtowardlumen, outeroutward. Crosssectionpolygon16sides/bend48segments; expected1mesh3264triangles actualexportcountauthoritative. Totalapproxartistbbox .424x.624x.024m, bottomz0 topz.024,notphysicallength/capacity/compatibilityspecification. TrueopenlumenandclearbetweenUarms. Analyticaldarkrubber(.035,.043,.040,1),metallic0roughness.78zeroimages. OriginalscriptgeometrylocalMixar/bpy,no realbrandproductreference/no paidservicecredits. Noletters/numbers/symbols/logo. Noopeningclosingmechanic/animation/nav/collision/physics/gameplay/engine. Do notcertifyfuelcompatibility/pressure/flow/storage/fire/load/engineering/safety, noadvicefortransferprocedures. Iconandtransfermechanicpending. ExistingmodelsimmutableSTOPpreserved,noGodot/regression. Staticvisualpropnotfunctionaldevice.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    scope=SCOPE
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/portable-fuel-container/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':scope,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/portable-fuel-container/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/transfer_hose_prop/ownership.json','scope':scope,'authorization':AUTH,'model':'assets/environment_3d/transfer_hose_prop/mangueira_transferencia.glb','output':'output/transfer-hose-prop','protected_baseline':'output/transfer-hose-prop/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
