"""Exclusively reserve one static open-state timber window, preserving prior exports."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/timber-open-window-insert'
ASSET='timber_open_window_insert'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Porta e janela: ONE original static OPEN two-leaf timber window/shutter visual state, four frame pieces/two sideways-folded opaque leaves/four rear battens/four analytical dark static mounting spacers=14closedboxes/168triangles expected. Artist Z-up frame identical nominal closed family: jamb_left x[-.71,-.59],jamb_right x[.59,.71],y[-.06,.06],z[.12,1.60];sillx[-.71,.71],samey,z0...12;lintelsamexy,z1.60..1.72. Open leaf_left x[-1.30,-.65],right[.65,1.30],y[-.18,-.14],z[.06,1.66]. Four wooden battens behind leaf: leftx[-1.26,-.67],right[.67,1.26],y[-.14,-.10],z[.36,.48] and[1.24,1.36]. Leaves/battens can be understood as closed nominal geometry rotated180about vertical artistic pivots(-.65,-.12),(.65,-.12); static pose only, no verified kinematics/hardware. Four dark rectangular mounting spacers: leftx[-.71,-.65],right[.65,.71],y[-.14,-.06],z[.30,.42] and[1.30,1.42]. Each spacer rearface contacts framefront and frontface contacts leafrear with .06*.12m patch. Keep battens away from spacers (differentX except boundaries). Aperture truly open x[-.59,.59],z[.12,1.60] through depth, no glass/backing/central leaf. Approxartist envelope2.60x.24x1.72m revisable. Existing woodPBR verifiedCC0 plus analyticalframe/darkmetal spacers; no credits/services. New state namespace, preserve closedwindow exported bytes/no rebuild previousasset. No wall/building/terrain/people/text/logos/symbols/animation/navigation/collision/physics/gameplay/working hinge/latch/handles/security/weather/engineering/load/installation claims. Static mounting blocks not certified detailed hinge design. Datum authoring only. STOP preserved noGodot/regression.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    # Standoffs sit between batten elevations, avoiding positive-volume overlap.
    scope=SCOPE.replace('z[.30,.42] and[1.30,1.42]','z[.62,.74] and[1.00,1.12]').replace('Keep battens away from spacers (differentX except boundaries).','Battens and spacers have disjoint Z intervals.')
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/timber-closed-window-insert/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':scope,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/timber-closed-window-insert/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/timber_open_window_insert/ownership.json','scope':scope,'authorization':AUTH,'model':'assets/environment_3d/timber_open_window_insert/janela_madeira_aberta.glb','output':'output/timber-open-window-insert','protected_baseline':'output/timber-open-window-insert/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
