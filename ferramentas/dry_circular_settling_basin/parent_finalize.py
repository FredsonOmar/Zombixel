"""Close this basin's actual staging/resource/render gates; never launch the engine."""
from pathlib import Path
import json
import struct
import numpy as np
from PIL import Image
import acceptance as a
import cavity_checks as cavity

ROOT, SOURCE, OUT = a.ROOT, a.SOURCE, a.OUT
BUILDOUT = OUT/'raw-build'
RENDER = OUT/'renders-independent-reimport-v2'
EXE = Path('C:/Program Files/Mixar/mixar.exe')


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def identity(path):
    p = Path(path)
    return str((p if p.is_absolute() else ROOT/p).resolve()).casefold()


def require(snapshot):
    normalized = {identity(k): v for k, v in snapshot.items()}
    for path in (SOURCE/'build.py', SOURCE/'ownership.json', EXE):
        if normalized.get(identity(path)) != a.sha(path):
            raise ValueError('Missing/stale build dependency: '+str(path))


def verify():
    claim = a.guard()
    model = BUILDOUT/'basin_a.glb'
    digest = a.sha(model)
    assert a.sha(BUILDOUT/'basin_b.glb') == digest
    pair = read(BUILDOUT/'pair-receipt.json')
    snapshots = pair['snapshots']
    assert len(snapshots) == 3 and len(pair['runs']) == 2
    assert pair['identical'] and pair['dependencies_unchanged']
    assert snapshots[0] == snapshots[1] == snapshots[2]
    assert pair['model_sha256'] == [digest, digest]
    for snapshot in snapshots:
        require(snapshot)
    for run, name in zip(pair['runs'], ('basin_a.glb', 'basin_b.glb')):
        assert run['exit_code'] == 0
        command = run['command']
        assert identity(command[0]) == identity(EXE)
        assert command[1:6] == ['-b', '--factory-startup', '--python-exit-code', '5', '--python']
        assert identity(command[6]) == identity(SOURCE/'build.py') and command[7] == '--'
        assert identity(command[8]) == identity(BUILDOUT/name) and len(command) == 9
        assert Path(run['log']).is_file() and Path(run['log']).stat().st_size > 0
    recipe_controls = {}
    for label, snapshot in [('empty', {}), ('missing_builder', {k: v for k, v in snapshots[0].items() if identity(k) != identity(SOURCE/'build.py')})]:
        try:
            require(snapshot)
        except ValueError:
            recipe_controls[label] = True
        else:
            raise AssertionError('Incomplete recorded recipe accepted')
    geometry = read(OUT/'parent-geometry.json')
    assert geometry['passed'] is True and not geometry['errors'] and geometry['sha256'] == digest
    assert geometry['dependencies'] == a.dependencies()
    cavity_report = read(OUT/'parent-cavity.json')
    spec = read(SOURCE/'specification.json')
    current_cavity = cavity.evaluate(model, spec)
    assert cavity_report == current_cavity and cavity_report['passed'] is True
    assert len(geometry['directional_supports']) == 36 and all(r['passed'] for r in geometry['directional_supports'])
    assert all(geometry['whole_assembly_ground_controls'].values())
    raw, parts, _ = a.reader.load(model)
    doc = json.loads(raw[20:20+struct.unpack_from('<I', raw, 12)[0]])
    expected = {'matte_warm_concrete': ([.48, .44, .38, 1], 0., .9), 'muted_dark_metal': ([.12, .14, .15, 1], .65, .8)}
    material_roles = {'concrete': 'matte_warm_concrete', 'metal': 'muted_dark_metal'}
    materials = {m['name']: m for m in doc['materials']}
    assert set(materials) == set(expected) and not doc.get('images') and not doc.get('textures')
    for name, (color, metallic, roughness) in expected.items():
        mat = materials[name]
        pbr = mat['pbrMetallicRoughness']
        assert np.max(abs(np.asarray(pbr['baseColorFactor'])-color)) < 1e-6
        assert abs(pbr.get('metallicFactor', 1)-metallic) < 1e-6
        assert abs(pbr.get('roughnessFactor', 1)-roughness) < 1e-6
        assert mat.get('alphaMode', 'OPAQUE') == 'OPAQUE' and not any(mat.get('emissiveFactor', [0, 0, 0]))
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            assert doc['materials'][primitive['material']]['name'] == material_roles[spec['parts'][node['name']]['material']]
            assert set(primitive['attributes']) == {'POSITION', 'NORMAL'}
    manifest = read(RENDER/'manifest.json')
    assert manifest['model_sha256'] == digest and identity(manifest['model']) == identity(model)
    assert manifest['renderer_script_sha256'] == a.sha(SOURCE/'render_reimport_independent.py')
    assert set(manifest['images']) == {'whole', 'opposite', 'elevated', 'detail'}
    visual = read(RENDER/'parent-visual-inspection.json')
    assert visual['source_sha256'] == digest and visual['technical_preview_inspected'] is True
    assert visual['human_appearance_approved'] is False and visual['reviewer_role'] == 'parent_independent_pixel_review'
    for name, info in manifest['images'].items():
        path = Path(info['path'])
        assert path.parent.resolve() == RENDER.resolve()
        assert a.sha(path) == info['sha256'] == visual['images'][name]
        with Image.open(path) as image:
            image.load()
            assert image.size == (1200, 1200) and np.ptp(np.asarray(image.convert('RGB')).astype(float)) > 10
    baseline = read(OUT/'protected-baseline.json')
    differences = []
    for relative, expected_hash in baseline.items():
        path = ROOT/relative
        actual = a.sha(path) if path.is_file() else None
        if actual != expected_hash:
            differences.append(dict(path=relative, baseline_sha256=expected_hash, current_sha256=actual, attribution='Observed only; no restoration or writer attribution'))
    assert a.guard() == claim
    return dict(passed=True, sha256=digest, bytes=len(raw), meshes=geometry['meshes'], triangles=geometry['triangles'], materials=len(materials), bounds_z_up=geometry['bounds_z_up'], interfaces=len(geometry['interfaces']), directional_supports=geometry['directional_supports'], distinct_pairs=geometry['distinct_pairs'], interface_mutations=sum(len(r['cases']) for r in geometry['interface_controls']), contributing_triangle_removals=sum(len(r['contributing_triangle_removals']) for r in geometry['interface_controls']), cavity_rays=cavity_report['sample_count'], cavity_negative_controls=cavity_report['negative_controls'], opening_subvolumes=len(geometry['opening_volumes']), recipe_negative_controls=recipe_controls, baseline_files=len(baseline), baseline_unchanged=len(baseline)-len(differences), observed_differences=differences, central_stop_present=Path('C:/Projects/regression-automation/state/STOP').exists(), human_appearance_approved=False, engine_integration=False, sources=[], build_receipt_sha256=a.sha(BUILDOUT/'pair-receipt.json'), acceptance_dependencies=a.dependencies(), cavity_verifier_sha256=a.sha(SOURCE/'cavity_checks.py'), finalizer_sha256=a.sha(Path(__file__)), render_manifest_sha256=a.sha(RENDER/'manifest.json'), visual_receipt_sha256=a.sha(RENDER/'parent-visual-inspection.json'), limitations=visual['observations']+['Recorded build-time snapshots cover builder, claim and Mixar executable; exporter modules were not snapshotted across the historical raw builds.'])


def main():
    result = verify()
    path = OUT/'parent-completion.json'
    if path.exists():
        assert read(path) == result, 'Do not overwrite changed receipt'
    else:
        with path.open('x', encoding='utf8') as stream:
            json.dump(result, stream, indent=2, allow_nan=False, default=a.encode)
    assert read(path)['passed'] is True
    print(json.dumps({k: result[k] for k in ('passed', 'sha256', 'bytes', 'meshes', 'triangles', 'interfaces', 'baseline_files', 'baseline_unchanged')}, indent=2))


if __name__ == '__main__':
    main()
