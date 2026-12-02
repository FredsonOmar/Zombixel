"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/rural-timber-broken-fence'
ASSET = 'rural_timber_broken_fence'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'Selected Cerca e muro damaged variants STATIC VISUAL single broken straight timber fence module. Two founded posts/two mineralfootings, bottomrailintact, middleandupperrails eachbrokenintotwoattachedcantileverstubs with distinctlyunequalobliquefractureendfaces and actualcentralgaps. No loosefloatingfragments, fallenboards, splinters, violence or runtimebreaksystem. One original damage state, independentauthoringsource/export preservesintactstraightandcornerGLBsunchanged. Adoptartistpostcenters(-1,0),(1,0),width.16,z.10..1.45,footing.34squareground0...10. Bottomrailfullx[-.92,.92]y±.0325 z.35...45; middlestubs z.75...85 leftx-.92..approx-.25,rightapprox.25...92; upperstubs z1.15..1.25 leftx-.92..approx-.40,rightapprox.35...92; oblique fracture endpoint positions authored per z, closedconvexprisms. Everyrail/stubbasefacefullpositiveareacontactpostinnerface; stubsnot supportedacrossmissingcenter. Proposed2.34x.34x1.45m artisticrevisable. Original localMixar/bpyexistingverifiedwoodPBRanalyticalmineral noexternalcredits. No loop/gate/rope/person/walker/animal/terrain/textlogo/anime/physics/navigation/collision/gameplay/load/engineering/safety/containmentcertification; damageisvisualonly notdestroyablemechanic.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/rural-timber-straight-fence/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/rural-timber-straight-fence/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/rural_timber_broken_fence/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/rural_timber_broken_fence/cerca_rural_quebrada.glb', 'output': 'output/rural-timber-broken-fence', 'protected_baseline': 'output/rural-timber-broken-fence/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
