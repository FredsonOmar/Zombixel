"""Exclusively reserve one static open-state timber window, preserving prior exports."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/timber-open-door-insert'
ASSET='timber_open_door_insert'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Porta e janela ONE original static OPEN180 timber door visual state. Three dark framepieces/two woodraisedpanels/onesolidwoodleaf/fivepartopenUgrip/twodarkmountblocks=13closedboxes156triangles expected. ArtistZup frameunchanged nominal:jamb_leftx[-.60,-.45],right[.45,.60],y[-.06,.06],z0..2.12;headerx[-.60,.60],samey,z2.12..2.24. Independently authored openleafx[-1.53,-.51],y[-.18,-.14],z.03..2.10. Panelsx[-1.41,-.63],y[-.14,-.12],z[.22,.88],[1.18,1.96]. Pads lowerx[-1.50,-1.44],y[-.14,-.12],z[.98,1.04];upper samexy,z[1.12,1.18]. Standofflowerx[-1.485,-1.455],y[-.12,-.06],z[.995,1.025];upper samexy,z[1.135,1.165]. Gripbarx[-1.485,-1.455],y[-.06,-.03],z[.995,1.165]. Two mountingblocks x[-.60,-.51],y[-.14,-.06],z[.45,.57],[1.45,1.57]; contactjambfrontandopenleafrear .09x.12 each, disjointpanelsandhandle. Geometry equivalent to previousclosedleafassembly reflected180aboutartistverticalpivot(-.51,-.12):xprime=-1.02-x,yprime=-.24-y, sameZ; NOT proven kinematics/hardware, no importing/reexporting priorGLB. Clearcentralaperturex[-.45,.45],z[0,2.12] noleaf/glass/backing/threshold. Approxenvelope2.13x.24x2.24artistmrevisable. ExistingverifiedwoodPBRCC0/frameanalytical/gripandmountmetal .045,.05,.055,1 metallic.8 roughness.4. Staticmountsnotdetailedfunctionalhinges,nooperability/locks/animation/collision/nav/physics/gameplay/wall/building/terrain/people/text/logos/services/credits. Noengineering/load/security/installation/clearancecertification. Olderclosedboardeddoorandwindowsimmutable. STOPpreserved noGodot/regression.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    scope=SCOPE
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/timber-open-window-insert/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':scope,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/timber-open-window-insert/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/timber_open_door_insert/ownership.json','scope':scope,'authorization':AUTH,'model':'assets/environment_3d/timber_open_door_insert/porta_madeira_aberta.glb','output':'output/timber-open-door-insert','protected_baseline':'output/timber-open-door-insert/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
