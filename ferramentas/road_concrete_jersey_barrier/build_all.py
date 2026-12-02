"""Build twice in fresh Mixar processes and independently validate staging GLBs."""
import hashlib
import importlib.util
import json
import struct
import subprocess
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/road-concrete-jersey-barrier'
STAGE = OUT / 'staging'
MIXAR = Path('C:/Program Files/Mixar/mixar.exe')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def guard():
    claim, production = read(HERE / 'ownership.json'), read(HERE / 'production.json')
    if (claim.get('asset_id') != 'road_concrete_jersey_barrier' or production.get('asset_id') != claim['asset_id']
            or claim.get('owner') != 'fuel-market-urban-industrial-follow-on' or production.get('owner') != claim['owner']
            or claim.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')
            or not claim.get('token')):
        raise ValueError('ownership or production guard failed')
    return claim['token']


def uniform_inversion(a, tangent):
    """Prove each indexed corner has valid XYZ and strictly inverted handedness."""
    count = 0
    for mesh in a.doc.get('meshes', []):
        for prim in mesh['primitives']:
            if prim.get('mode', 4) != 4:
                return False
            attrs = prim['attributes']
            p, uv, ns, ts = [a.accessor(attrs[k])[1] for k in ('POSITION', 'TEXCOORD_0', 'NORMAL', 'TANGENT')]
            ids = [v[0] for v in a.accessor(prim['indices'])[1]] if 'indices' in prim else list(range(len(p)))
            if len(ids) % 3 or not len(p) == len(uv) == len(ns) == len(ts):
                return False
            for i in range(0, len(ids), 3):
                tri = ids[i:i+3]
                points, uvs = [p[j] for j in tri], [uv[j] for j in tri]
                for j in tri:
                    r = tangent.triangle_basis(points, uvs, [ns[j]] * 3, [ts[j]] * 3)
                    if (r['uv_degenerate'] or r['checked_corners'] != 3 or r['bad_corners'] != 3
                            or r['min_tangent_alignment'] < .98 or r['min_signed_bitangent_alignment'] >= -1e-6):
                        return False
                    count += 1
    return count > 0


def repair(source, target):
    parser = load('jersey_barrier_validator', ROOT / 'ferramentas/fuel_station/validate.py')
    tangent = load('jersey_barrier_tangent', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py')
    audit = parser.Audit(source)
    resource = audit.run()
    if resource['errors'] or resource['warnings']:
        raise ValueError('raw resource validation failed: ' + json.dumps(resource))
    before = tangent.audit_tangent_basis(audit)
    raw = source.read_bytes()
    data = bytearray(raw)
    changed = False
    if not before['passed']:
        if before['attribute_errors'] or before['uv_degenerate_triangles'] or not uniform_inversion(audit, tangent):
            raise ValueError('tangent mismatch is not a proven uniform W inversion: ' + json.dumps(before))
        base = 28 + struct.unpack_from('<I', data, 12)[0]
        offsets = set()
        for mesh in audit.doc['meshes']:
            for prim in mesh['primitives']:
                acc = audit.doc['accessors'][prim['attributes']['TANGENT']]
                view = audit.doc['bufferViews'][acc['bufferView']]
                if acc['componentType'] != 5126 or acc['type'] != 'VEC4' or view['buffer'] != 0 or 'sparse' in acc:
                    raise ValueError('unsupported tangent storage')
                for i in range(acc['count']):
                    offset = base + view.get('byteOffset', 0) + acc.get('byteOffset', 0) + i * view.get('byteStride', 16) + 12
                    if offset < base or offset + 4 > len(data):
                        raise ValueError('tangent outside binary chunk')
                    offsets.add(offset)
        for offset in offsets:
            value = struct.unpack_from('<f', data, offset)[0]
            if abs(value) != 1:
                raise ValueError('invalid handedness')
            struct.pack_into('<f', data, offset, -value)
        changed = True
    target.write_bytes(data)
    final = parser.Audit(target)
    resource = final.run()
    after = tangent.audit_tangent_basis(final)
    if resource['errors'] or resource['warnings'] or not after['passed']:
        raise ValueError('final validation failed: ' + json.dumps({'resource': resource, 'tangent': after}))
    write(target.with_suffix('.repair.json'), {'raw_sha256': sha(source), 'sha256': sha(target), 'repaired_uniform_w': changed, 'before': before, 'after': after})
    return resource


def run(args, log):
    env=dict(os.environ)
    if Path(args[0])==MIXAR:env['ROAD_BARRIER_CLAIM_TOKEN']=guard()
    proc = subprocess.run([str(x) for x in args], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_bytes(proc.stdout)
    if proc.returncode:
        raise RuntimeError('command failed; see ' + str(log))
    return proc.stdout


def main():
    token = guard()
    if not (HERE / 'build.py').is_file():
        raise FileNotFoundError('build.py not available')
    STAGE.mkdir(parents=True, exist_ok=True)
    hashes, source_sets = [], []
    for suffix in ('a', 'b'):
        raw, final = STAGE / ('raw-' + suffix + '.glb'), STAGE / ('final-' + suffix + '.glb')
        # Never consume a stale artifact if a producer silently fails to write it.
        for path in (raw, raw.with_suffix('.build.json'), final):
            path.unlink(missing_ok=True)
        run([MIXAR, '-b', '--factory-startup', '-t', '4', '--python-exit-code', '5', '--python', HERE / 'build.py', '--', '--output', raw], STAGE / ('build-' + suffix + '.log'))
        if guard() != token:
            raise RuntimeError('claim changed during build')
        resource = repair(raw, final)
        check = STAGE / ('idempotence-' + suffix + '.glb')
        repair(final, check)
        if sha(check) != sha(final):
            raise ValueError('repair is not idempotent')
        output = run([sys.executable, '-B', HERE / 'audit_export.py', final], STAGE / (suffix + '-audit_export.log'))
        report = json.loads(output)
        if not report['passed'] or report['sha256'] != sha(final):
            raise ValueError('audit failed or references different GLB')
        for name in ('test_geometry','test_joints','check_material'):
            output=run([sys.executable,'-B',HERE/(name+'.py'),final],STAGE/(suffix+'-'+name+'.log'))
            proof=json.loads(output)
            if proof.get('passed') is not True or proof.get('sha256')!=sha(final):
                raise ValueError(name+' failed or references a different GLB')
        hashes.append(sha(final))
        source_sets.append(read(raw.with_suffix('.build.json'))['sources'])
    if hashes[0] != hashes[1] or source_sets[0] != source_sets[1] or guard() != token:
        raise ValueError('builds, sources or claim differ')
    for row in source_sets[1]:
        if not all(k in row for k in ('path', 'sha256', 'role', 'license')):
            raise ValueError('incomplete source provenance')
        path = (ROOT / row['path']).resolve()
        if not path.is_relative_to(ROOT) or sha(path) != row['sha256']:
            raise ValueError('source hash mismatch: ' + row['path'])
    dims = report['scene_geometry']['dimensions']
    stats = resource['statistics']
    write(STAGE / 'final-b.asset.json', {'asset_id': 'road_concrete_jersey_barrier', 'sha256': hashes[1], 'meshes': stats['meshes'], 'triangles': stats['triangles'], 'sources': source_sets[1], 'dimensions_m_z_up': [dims[0], dims[2], dims[1]], 'method': 'Original local Mixar/bpy scripted geometry'})
    dependencies = [HERE / 'build.py', HERE / 'audit_export.py', ROOT / 'ferramentas/neighborhood_garage_row/audit_export.py', ROOT / 'ferramentas/fuel_station/validate.py', ROOT / 'ferramentas/structure_completion_batch/tangent_check.py']
    dependencies += [HERE/'geometry_common.py',HERE/'test_geometry.py',HERE/'test_joints.py',HERE/'check_material.py',ROOT/'ferramentas/bulk_material_storage_bays/test_joints.py',ROOT/'assets/residential_quality/PROVENANCE.json']
    dependencies += [(ROOT / row['path']).resolve() for row in source_sets[1]]
    write(OUT / 'repeatability.json', {'identical': True, 'sha256': hashes[1], 'build_script_sha256': sha(HERE / 'build.py'), 'pipeline_sha256': sha(Path(__file__)), 'files': [p.relative_to(ROOT).as_posix() for p in (STAGE / 'final-a.glb', STAGE / 'final-b.glb')], 'dependencies': {p.relative_to(ROOT).as_posix(): sha(p) for p in dependencies}})
    print('TWO FRESH BUILDS VERIFIED', hashes[1])


if __name__ == '__main__':
    main()
