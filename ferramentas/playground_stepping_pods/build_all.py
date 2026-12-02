"""Staging-only build, raw measurement, proof-gated tangent fix and metadata."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, struct, subprocess, sys

RECIPE = ('build.py', 'build_all.py', 'audit_export.py', 'test_geometry.py')
DEPENDENCIES = ('ferramentas/roadside_return_point/audit.py', 'ferramentas/hospital_laboratory/audit.py', 'ferramentas/plaza_clock_tower/roof_check.py', 'ferramentas/park_drinking_fountain/validate_supports.py')
OWNER = 'water-tower-footbridge-continuous-structures'

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/playground-stepping-pods'

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n', encoding='utf-8')

def run(args, log, allowed=(0,)):
    p = subprocess.run([str(x) for x in args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_bytes(p.stdout)
    if p.returncode not in allowed:
        raise RuntimeError('command failed: see ' + str(log))

def correct(raw, report):
    data = bytearray(raw)
    if report['sha256'] != sha(raw) or report['errors']:
        raise ValueError('raw report invalid or does not match input')
    if report['status'] == 'PASS' and not report['warnings']:
        return raw, 'already_correct'
    n = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20+n]); base = 28+n
    if len(report['primitives']) != sum(len(m['primitives']) for m in doc['meshes']):
        raise ValueError('incomplete primitive audit')
    offsets = set()
    for item in report['primitives']:
        t = item['tangent_basis']; samples = t['vertex_triangle_samples']
        if (not samples or t['handedness_mismatch_samples'] != samples or
            any(t[k] for k in ('opposite_tangent_direction_samples', 'uv_degenerate_triangles',
                'geometric_degenerate_triangles_skipped', 'normal_tangent_nonorthogonal_vertices_over_0_02'))):
            raise ValueError('basis not uniformly inverted or invalid')
        index = doc['meshes'][item['mesh']]['primitives'][item['primitive']]['attributes']['TANGENT']
        a = doc['accessors'][index]; v = doc['bufferViews'][a['bufferView']]
        if a['componentType'] != 5126 or a['type'] != 'VEC4' or v.get('buffer', 0) != 0 or 'sparse' in a:
            raise ValueError('unsupported tangent storage')
        for i in range(a['count']):
            offset = base + v.get('byteOffset', 0) + a.get('byteOffset', 0) + i*v.get('byteStride', 16) + 12
            if offset < base or offset+4 > len(data):
                raise ValueError('tangent outside GLB')
            offsets.add(offset)
    for offset in offsets:
        w = struct.unpack_from('<f', data, offset)[0]
        if abs(abs(w)-1) > 1e-6:
            raise ValueError('invalid handedness')
        struct.pack_into('<f', data, offset, -w)
    return bytes(data), 'uniform_inverted_w_corrected'

def claim_data(a, p):
    if (a.get('asset_id') != 'playground_stepping_pods' or p.get('asset_id') != a.get('asset_id')
        or a.get('owner') != OWNER or p.get('owner') != OWNER or not a.get('token')
        or p.get('claim_token') != a.get('token') or a.get('status') not in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def claim():
    return claim_data(*(json.loads((HERE/n).read_text(encoding='utf8')) for n in ('ownership.json', 'production.json')))

def main():
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    target = parser.parse_args().output.resolve()
    if target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise ValueError('output must be a fresh staging subdirectory')
    token = claim()
    target.mkdir(parents=True, exist_ok=False)
    OUT = target
    wrapper = target/'isolated_runner.py'
    wrapper.write_text("import importlib.util\nfrom pathlib import Path\n"
        + "s=importlib.util.spec_from_file_location('pipeline', "+repr(str(HERE/'build_all.py'))+")\n"
        + "p=importlib.util.module_from_spec(s); s.loader.exec_module(p)\n"
        + "b=p.load('author', "+repr(str(HERE/'build.py'))+")\n"
        + "b.OUT=Path("+repr(str(target))+"); b.claim=p.claim; b.main()\n", encoding='utf8')
    run(['C:/Program Files/Mixar/mixar.exe', '-b', '--factory-startup', '--threads', '4',
         '--python-exit-code', '5', '--python', wrapper], OUT/'build.log')
    if claim() != token:
        raise RuntimeError('ownership changed')
    audit = ROOT/'ferramentas/roadside_return_point/audit.py'
    run([sys.executable, audit, OUT/'raw.glb', '--report', OUT/'raw-audit.json'], OUT/'raw-audit.log', (0,1))
    raw = (OUT/'raw.glb').read_bytes()
    report = json.loads((OUT/'raw-audit.json').read_text(encoding='utf-8'))
    fixed, action = load('pods_correction', HERE/'audit_export.py').correct_bytes(raw, report)
    (OUT/'corrected.glb').write_bytes(fixed)
    run([sys.executable, audit, OUT/'corrected.glb', '--report', OUT/'corrected-audit.json'], OUT/'corrected-audit.log')
    final = json.loads((OUT/'corrected-audit.json').read_text(encoding='utf-8'))
    if final['sha256'] != sha(fixed) or final['errors'] or final['warnings']:
        raise ValueError('final audit failed')
    if claim() != token:
        raise RuntimeError('ownership changed')
    write(OUT/'correction.json', {'raw_sha256': sha(raw), 'corrected_sha256': sha(fixed), 'action': action})
    write(OUT/'candidate.asset.json', {'file':'corrected.glb', 'sha256':sha(fixed),
        'raw_sha256':sha(raw), 'tangent_correction':action,
        'method':'original local Mixar/bpy geometry; analytical scalar materials',
        'meshes':len(final['geometry_evidence']['instances']),
        'triangles':sum(p['triangles'] for p in final['primitives']),
        'bounds_gltf_y_up':final['geometry_evidence']['bounds'], 'sources':[],
        'inventory':'inventory.json', 'status':'staging_not_published',
        'recipe_hashes':{n:sha((HERE/n).read_bytes()) for n in RECIPE},
        'dependency_hashes':{n:sha((ROOT/n).read_bytes()) for n in DEPENDENCIES}})
    print('staging complete:', sha(fixed), action)

if __name__ == '__main__':
    main()
