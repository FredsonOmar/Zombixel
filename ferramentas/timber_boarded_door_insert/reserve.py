"""Reserve the next distinct original rural structure without overwrites."""
from pathlib import Path
import hashlib
import json
import uuid

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/timber-boarded-door-insert'
ASSET = 'timber_boarded_door_insert'
OWNER = 'fuel-market-urban-industrial-follow-on'
SCOPE = 'Selected Porta e janela ONE boarded door STATIC VISUAL INSERT, original static design3paintedframepieces2jambs+header/onesolidplainwoodoverlayleaf/TWOverticalwoodmountingrunnersonframefaces/THREEhorizontalwoodcrossboardscontactbothrunners. Nohinge/handle/raisedpanels/lock/barriermechanic. Nominalartistframeascloseddoor:jambsx[-.60,-.45],[.45,.60],y[-.06,.06],z0..2.12;headerx[-.60,.60]samey,z2.12..2.24. Leafx[-.51,.51]y[-.10,-.06]z.03..2.10. Runnersx[-.60,-.51],[.51,.60]y[-.14,-.06]z.20..2.00; adjacentleafedgesonlynooverlap. Crossboardsspanx[-.60,.60],y[-.18,-.14],z[.40,.60],[.95,1.15],[1.50,1.70];eachrearboardpatch.09x.20onrunnerfrontface. Solidleafbehindcrossbarsnotemptywindow; centralairgapbetweenleafandbarsy[-.14,-.10]intentionalrunneroffset. Nineclosedboxes108trianglesexpectedapprox1.2x.24x2.24artistmrevisable. OriginalMixarscriptexistingverifiedwoodPBRframeanalytical noexternalcredits/services. No existingcloseddoor/windowGLBchanges. Visualcontactsnotphysicalbarricading/securingrecipe/load/engineeringsecuritycertification. Authoringdatum0notinstalledgroundwall. Nopeople/terrain/textlogos/animation/physics/navigation/collision/gameplay/operability/functionallocks/nailsunlessrequestedcurrentlynone.'
AUTH = 'Standing faça sem parar; sequential original local Mixar/bpy, no intermediate approval gate or aesthetic acceptance; no paid services, Godot or gameplay integration.'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def exclusive(path, data):
    with path.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')

def main():
    assert Path('C:/Projects/regression-automation/state/STOP').is_file()
    previous = json.loads((ROOT / 'output/timber-closed-door-insert/delivery.json').read_text(encoding='utf8'))
    assert previous['state'] == 'visual_resource_delivered_human_engine_integration_pending'
    assert sha(ROOT / previous['model']) == previous['sha256']
    assert not (ROOT / 'assets/environment_3d' / ASSET).exists()
    assert not OUT.exists() and not (HERE / 'production.json').exists()
    claim = {'asset_id': ASSET, 'owner': OWNER, 'token': uuid.uuid4().hex, 'status': 'reserved', 'scope': SCOPE, 'authorization': AUTH}
    exclusive(HERE / 'ownership.json', claim)
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    OUT.mkdir(exist_ok=False)
    paths = set(json.loads((ROOT / 'output/timber-closed-door-insert/protected-baseline.json').read_text(encoding='utf8')))
    for folder in ('assets', 'scripts', 'scenes', 'tests'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and path.suffix.lower() not in ('.md', '.import'):
                paths.add(path.relative_to(ROOT).as_posix())
    paths.update(('project.godot', 'AGENTS.md', 'docs/context/HANDOFF.md', 'docs/context/JOURNAL.md'))
    baseline = {path: sha(ROOT / path) for path in sorted(paths) if (ROOT / path).is_file()}
    exclusive(OUT / 'protected-baseline.json', baseline)
    production = {'asset_id': ASSET, 'owner': OWNER, 'status': 'claimed_production_pending', 'claim': 'ferramentas/timber_boarded_door_insert/ownership.json', 'scope': SCOPE, 'authorization': AUTH, 'model': 'assets/environment_3d/timber_boarded_door_insert/porta_barricada.glb', 'output': 'output/timber-boarded-door-insert', 'protected_baseline': 'output/timber-boarded-door-insert/protected-baseline.json', 'baseline_files': len(baseline), 'printed_language': 'en_if_any_no_text_planned', 'human_approval': 'pending', 'godot': 'not_run_STOP_preserved', 'integration': 'not_authorized'}
    exclusive(HERE / 'production.json', production)
    assert json.loads((HERE / 'production.json').read_text(encoding='utf8')) == production
    assert json.loads((HERE / 'ownership.json').read_text(encoding='utf8')) == claim
    print('CLAIM VERIFIED', ASSET, OWNER, 'reserved; token [REDACTED]; baseline', len(baseline))

if __name__ == '__main__':
    main()
