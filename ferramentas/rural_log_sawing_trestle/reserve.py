"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/rural-log-sawing-trestle'
ASSET = 'rural_log_sawing_trestle'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'One original static empty rural log-sawing trestle/sawbuck: TWO separate X-shaped timber end frames, four angled legs with actual flat grounded lower ends, open upper V cradles, longitudinal tie rails joining the end frames and restrained rigid cosmetic metal connector plates at the crossed-leg contacts if needed. Original fixed non-folding environmental prop approximately1.5x0.85x1.05m artistic envelope revisable. Distinct from hay feeder, firewood shelter, table, livestock ramp, stile and gate. No log/firewood/saw/blade/tool/rope/people/animal/terrain/text/mark/logo/folding/animation/navigation/collision/gameplay. No load, cutting safety, ergonomics, machinery or engineering certification. Original local scripted Mixar/bpy with verified existing timber PBR and honest analytical dark metal where used, no external services/credits.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/rural-timber-field-gate/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/rural-timber-field-gate/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/rural_log_sawing_trestle/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/rural_log_sawing_trestle/cavalete_serrar_lenha.glb', 'output': 'output/rural-log-sawing-trestle', 'protected_baseline': 'output/rural-log-sawing-trestle/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
