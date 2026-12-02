"""Claim the next static closed timber window without overwrites."""
from pathlib import Path
import hashlib,json,uuid
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/timber-closed-window-insert'
ASSET='timber_closed_window_insert'
OWNER='fuel-market-urban-industrial-follow-on'
SCOPE='Porta e janela: ONE static original closed two-leaf opaque timber window/shutter insert. Four dark painted frame pieces/two solid wood overlay leaves/four wood face battens, ten closed boxes, no glass. Artist nominal Z-up: jamb_left x[-.71,-.59], jamb_right x[.59,.71], both y[-.06,.06], z[.12,1.60]. Sill x[-.71,.71], y[-.06,.06], z[0,.12]; lintel same x/y z[1.60,1.72]. Leaf_left x[-.65,0], leaf_right x[0,.65], y[-.10,-.06], z[.06,1.66]; leaves meet at center seam x0 and overlap frame front at side/top/bottom patches. Left battens x[-.63,-.04], right battens x[.04,.63], both y[-.14,-.10], z[.36,.48] and[1.24,1.36]; each fully against own leaf face. 10 meshes/120triangles expected; envelope1.42x.20x1.72m artist revisable. TimberPBR original local Mixar/bpy and analytical frame. No external services/credits. Static visual proposal not final selected appearance; closed timber shutters not glass glazing or barricaded state. No hardware/hinges/locks/latch/sill ledge/handle/operability. No wall/building/terrain/people/text/logos/symbols/animation/navigation/collision/physics/gameplay. Datum authoring only no load/security/weather/engineering/installation certification. Earlier models immutable; no Godot/regression STOP preserved.'
AUTH='Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exclusive(p,d):
    with p.open('x',encoding='utf8') as f:json.dump(d,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous=json.loads((ROOT/'output/timber-boarded-door-insert/delivery.json').read_text(encoding='utf8'))
    assert previous['state']=='visual_resource_delivered_human_engine_integration_pending' and sha(ROOT/previous['model'])==previous['sha256']
    assert not (ROOT/'assets/environment_3d'/ASSET).exists() and not OUT.exists() and not (HERE/'production.json').exists()
    claim={'asset_id':ASSET,'owner':OWNER,'token':uuid.uuid4().hex,'status':'reserved','scope':SCOPE,'authorization':AUTH}
    exclusive(HERE/'ownership.json',claim);assert json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    OUT.mkdir(exist_ok=False)
    paths=set(json.loads((ROOT/'output/timber-boarded-door-insert/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets','scripts','scenes','tests'):
        for p in (ROOT/folder).rglob('*'):
            if p.is_file() and p.suffix.lower() not in ('.md','.import'):paths.add(p.relative_to(ROOT).as_posix())
    paths.update(('project.godot','AGENTS.md','docs/context/HANDOFF.md','docs/context/JOURNAL.md'))
    baseline={p:sha(ROOT/p) for p in sorted(paths) if (ROOT/p).is_file()};exclusive(OUT/'protected-baseline.json',baseline)
    production={'asset_id':ASSET,'owner':OWNER,'status':'claimed_production_pending','claim':'ferramentas/timber_closed_window_insert/ownership.json','scope':SCOPE,'authorization':AUTH,'model':'assets/environment_3d/timber_closed_window_insert/janela_madeira_fechada.glb','output':'output/timber-closed-window-insert','protected_baseline':'output/timber-closed-window-insert/protected-baseline.json','baseline_files':len(baseline),'printed_language':'en_if_any_no_text_planned','human_approval':'pending','godot':'not_run_STOP_preserved','integration':'not_authorized'}
    exclusive(HERE/'production.json',production)
    assert json.loads((HERE/'production.json').read_text(encoding='utf8'))==production and json.loads((HERE/'ownership.json').read_text(encoding='utf8'))==claim
    print('CLAIM VERIFIED',ASSET,OWNER,'reserved; token [REDACTED]; baseline',len(baseline))
if __name__=='__main__':main()
