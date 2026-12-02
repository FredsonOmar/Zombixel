"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/rural-timber-straight-fence'
ASSET = 'rural_timber_straight_fence'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'Selected Cerca e muro backlog STATIC VISUAL straight timber fence module: TWO founded upright square posts, THREE spaced horizontal timber rails in ONE straight bay, two identical low mineral ground footings. One straight design/one intact state, same adopted original nominal timber sizes/material/grain as corner module but standalone new authored export, not edited corner/tether model. Postcenters(-1,0),(1,0), postwidth.16,z.10..1.45, footing.34squareground0...10; railsx[-.92,.92]y[-.0325,.0325]z[.35,.45],[.75,.85],[1.15,1.25]. Full flat terminalfacescontacteachpostinnerface, wholepostbottomsupportedbyfooting. Proposed2.34x.34x1.45m artisticrevisable; no enginegrid/snap/installednetworkcompatibilitycertification. Original localscriptMixar/bpy verifiedexistingwoodPBR/analyticalmineral no servicescredits. No tie loop/gate/rope/walker/animal/person/terrain/textlogos/animation/physics/navigation/collision/gameplay/load/engineering/safety/containmentcertification. Preservepreviouscorner/corral/gate/tether. Finishes remaining straight shape of recorded fences before damaged variants/integration which remain pending.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/rural-timber-corner-fence/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/rural-timber-corner-fence/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/rural_timber_straight_fence/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/rural_timber_straight_fence/trecho_cerca_rural.glb', 'output': 'output/rural-timber-straight-fence', 'protected_baseline': 'output/rural-timber-straight-fence/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
