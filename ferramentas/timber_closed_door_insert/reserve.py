"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/timber-closed-door-insert'
ASSET = 'timber_closed_door_insert'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'Selected Porta e janela backlog ONE closed timber door visual INSERT, original static design:3paintedframepieces2jambs+header,onesolidwoodoverlayleaf,twooriginalraisedrectangularwoodpanelsandonesimpleopenUgrip5metalboxes(2pads2standoffs1bar). No wallbuilding/glass/window/barricadeboards/hinges/lockingmechanic. Jambsx[-.60,-.45],[.45,.60],y[-.06,.06],z0..2.12;headerx[-.60,.60]samey,z2.12..2.24;leafx[-.51,.51]y[-.10,-.06]z.03..2.10 overlayjambfrontsby.06eachfullheight2.07, intentionalvisualmountnotfunctionalhingedjoinery. Raisedpanelsx[-.39,.39],y[-.12,-.10],z[.22,.88],[1.18,1.96]. Handlepadsx[.42,.48]y[-.12,-.10]z[.98,1.04],[1.12,1.18]; standoffsx[.435,.465]y[-.18,-.12]z[.995,1.025],[1.135,1.165];outerbarx[.435,.465]y[-.21,-.18]z[.995,1.165]. Whole11closedboxpiecesapprox1.20x.27x2.24m artisticrevisable, uprightdatum0 notinstalledfloor/wallcert. ExistingverifiedwoodPBRleafpanels+analyticaldarkpaintframe/metalgrip nocredits/services. No textlogos/people/terrain/animation/physics/collision/navigation/gameplay/openclose/hingepivot/lock/security/load/engineeringcert. Previouswindow/fenceartifactsunchanged. Overlayleafcontactpatchesvisualonly—notrealinstallationorhingedoperation.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/boarded-window-insert/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/boarded-window-insert/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/timber_closed_door_insert/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/timber_closed_door_insert/porta_madeira_fechada.glb', 'output': 'output/timber-closed-door-insert', 'protected_baseline': 'output/timber-closed-door-insert/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
