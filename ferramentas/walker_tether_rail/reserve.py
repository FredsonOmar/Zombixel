"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/walker-tether-rail'
ASSET = 'walker_tether_rail'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'Selected backlog walker tether point VISUAL PROP ONLY: one static short timber fence bay of two grounded founded posts and three spaced timber horizontal rails with full flat terminal faces contacting inner post faces; one original small front-facing rectangular open metal tie loop at mainpost, two mounting pads flat against post, two projecting horizontal standoffs plus one outer vertical bar joined face-to-face, genuine rectangular aperture. Two mineral footings grounded, all visible contacts supported. Artistic envelope about2.2x.45x1.55m revisable. Broad original generic timber forms/analytic metal/mineral or verified existing wood maps, local script Mixar/bpy no external credits. No rope, walker, human, animal, animation, interaction code, capture/protection rules, navigation, collision, physics, engineering/load/safety certification, logos/letters/numbers/text, terrain or fence network. Selected prop production is NOT integration of tether mechanic. Preserve previous timber corral and field gate; standalone namespace/model.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/park-stone-sundial/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/park-stone-sundial/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/walker_tether_rail/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/walker_tether_rail/ponto_amarracao_walkers.glb', 'output': 'output/walker-tether-rail', 'protected_baseline': 'output/walker-tether-rail/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
