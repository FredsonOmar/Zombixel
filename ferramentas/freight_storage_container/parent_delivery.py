"""Independent container delivery/baseline reconciliation; never restore foreign work."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/freight-storage-container'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf8'))

def preservation():
    baseline = load(OUT / 'protected-baseline.json')
    observations = []
    for rel, expected in baseline.items():
        path = ROOT / rel
        actual = sha(path) if path.is_file() else None
        if actual == expected:
            continue
        record = {'path': rel, 'baseline_sha256': expected, 'current_sha256': actual,
                  'attribution': 'Observed difference only; writer not established'}
        if rel.startswith('assets/environment_3d/'):
            namespace = Path(rel).parts[2]
            claim = ROOT / 'ferramentas' / namespace / 'ownership.json'
            if claim.is_file():
                record['current_namespace_owner'] = load(claim).get('owner')
            metadata = path.with_suffix('.asset.json')
            if metadata.is_file():
                record['current_metadata_sha256'] = load(metadata).get('sha256')
                record['current_metadata_matches'] = record['current_metadata_sha256'] == actual
        observations.append(record)
    protected = [o for o in observations if not o['path'].startswith('assets/environment_3d/')]
    previous = load(ROOT / 'output/rural-watermill/parent-delivery.json')
    models = [previous['item']]
    models += load(ROOT / 'output/independent-structures-batch/manifest.json')['items']
    for namespace, filename in [('industrial_pipe_rack', 'portico_tubulacoes.glb'),
                                ('bicycle_parking_shelter', 'bicicletario_coberto.glb'),
                                ('industrial_cooling_tower', 'torre_resfriamento.glb'),
                                ('forest_lookout_tower', 'torre_observacao.glb'),
                                ('timber_mine_entrance', 'entrada_mina.glb')]:
        rel = 'assets/environment_3d/' + namespace + '/' + filename
        models.append({'model': rel, 'sha256': baseline[rel]})
    assert len(models) == 9 and len({m['model'] for m in models}) == 9
    previous_checks = [{'path': m['model'], 'unchanged': sha(ROOT / m['model']) == m['sha256']} for m in models]
    result = {'passed': not protected and all(c['unchanged'] for c in previous_checks),
              'baseline_files': len(baseline), 'baseline_unchanged': len(baseline) - len(observations),
              'observations_not_restored': observations, 'protected_nonasset_changes': protected,
              'previous_nine_models': previous_checks,
              'central_stop_preserved': Path('C:/Projects/regression-automation/state/STOP').exists()}
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-only', action='store_true')
    args = parser.parse_args()
    result = preservation()
    if not args.baseline_only:
        path = ROOT / 'output/independent-structures-batch/verify_delivery.py'
        spec = importlib.util.spec_from_file_location('container_independent_delivery', path)
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        claim = load(ROOT / 'ferramentas/freight_storage_container/ownership.json')
        assert claim['id'] == 'freight_storage_container' and claim['owner'] == 'fountain-follow-on-freight-container'
        result['item'] = verifier.verify_item(claim)
        assert load(ROOT / 'ferramentas/freight_storage_container/ownership.json') == claim
        result['scope'] = 'Final artifact/render/browser reconciliation; not engine, structural or human appearance acceptance.'
    target = OUT / ('baseline-reconciliation.json' if args.baseline_only else 'parent-delivery.json')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'passed': result['passed'], 'baseline_unchanged': result['baseline_unchanged'],
                      'baseline_files': result['baseline_files'], 'differences': [o['path'] for o in result['observations_not_restored']],
                      'delivery_verified': not args.baseline_only}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result['passed'] else 1)

if __name__ == '__main__':
    main()
