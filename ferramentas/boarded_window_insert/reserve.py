"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/boarded-window-insert'
ASSET = 'boarded_window_insert'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'Selected Porta e janela backlog static boarded window INSERT ONLY: rectangular four-piece frame with true opening, three separated horizontal timber boards mounted on front faces of both frame jambs, no glass/shutter/sash/hardwarewall/building. One closed/barricaded visual state and original design, open strips betweenboards. Artistframejambsx[-.71,-.59]and[.59,.71],y[-.06,.06],z[.12,1.60]; sillx[-.71,.71],y[-.06,.06],z[0,.12]; lintelsamex/y z[1.60,1.72]. Threeboardsspanx[-.71,.71]y[-.10,-.06],z[.30,.50],[.75,.95],[1.20,1.40], fullrectangularpatchonbothjambfrontfaces, naturalcantileveroveropening. Sevenclosedboxpieces, approx1.42x.16x1.72m artisticrevisable; independentwallmountinsert notfreestandingfunctional window/safetystructure. Framebottomauthoringdatum0 not claimingfloorgroundedarchitecturalinstallation. WoodboardsverifiedexistingPBR, restraineddarkpaintedframeanalyticalorverifiedmap nofakeglass. No house/wall/terrain/roof/rope/person/walker/textlogo/nailsifnotexplicit/animation/openingmechanic/barricadingrecipe/physics/navigation/collision/gameplay/engineeringload/safetysecuritycert. OriginallocalMixarbpy noexternalservicescredits. Prior fencevariantsremainimmutable; staticvisualproductionnotengineorbuildingintegration.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/rural-timber-broken-fence/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/rural-timber-broken-fence/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/boarded_window_insert/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/boarded_window_insert/janela_barricada.glb', 'output': 'output/boarded-window-insert', 'protected_baseline': 'output/boarded-window-insert/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
