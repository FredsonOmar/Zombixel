"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/rural-utility-pole'
ASSET = 'rural_utility_pole'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'One original static freestanding rural utility-pole visual prop: low grounded mineral footing, tall square-section timber pole, one transverse wooden crossarm attached to a flat pole face by positive area and THREE distinct glazed ceramic pin-insulator silhouettes seated on top of the crossarm with restrained dark support stems. Insulators have original authored ribbed rounded silhouettes, no manufacturer match. Approximate artistic envelope1.9x0.5x5.5m revisable, not electrical installation/voltage/clearance/code/climbability/load/engineering/safety certification. Distinct from transformer cabinet, telecom mast, water tower, clothesline and lighting pole. No wires/cables/energization/transformer/lamp/ladder/sign/text/logo/brand/terrain/people/animals/spark/electric simulation/animation/navigation/collision/gameplay. Original local script Mixar/bpy with verified existing timber PBR and analytical mineral/dark metal/glazed ceramic as appropriate, no external services/credits.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/rural-log-sawing-trestle/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/rural-log-sawing-trestle/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/rural_utility_pole/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/rural_utility_pole/poste_rural.glb', 'output': 'output/rural-utility-pole', 'protected_baseline': 'output/rural-utility-pole/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
