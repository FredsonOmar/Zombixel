"""Read-only SCAR GLB acceptance; no generation, gameplay or human approval.

python ferramentas/test_scar_assets.py
python ferramentas/test_scar_assets.py --check-script
python ferramentas/test_scar_assets.py --capture
The last two commands use a fresh scratch Godot project, never this game's project.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / 'assets/weapons/scar_reference_animated.glb'
CLIPS = {'idle', 'fire', 'reload', 'rack', 'inspect', 'equip', 'fold_stock'}
MODULES = {'WeaponMotion', 'SCAR_Reference_VisualOnly', 'MagazineModule',
           'ChargingHandleModule', 'TriggerPivot', 'EjectedCasing', 'StockPivot'}
COMPONENTS = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}
DIMENSIONS = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def load_glb(path=ASSET):
    require(path.is_file(), f'Asset not produced (not skipped): {path}')
    raw = path.read_bytes()
    require(len(raw) >= 28, 'Truncated GLB header')
    magic, version, size = struct.unpack_from('<III', raw)
    require((magic, version, size) == (0x46546C67, 2, len(raw)), 'Invalid GLB header')
    chunks = []
    offset = 12
    while offset < len(raw):
        require(offset + 8 <= len(raw), 'Truncated chunk header')
        length, kind = struct.unpack_from('<II', raw, offset)
        require(length % 4 == 0 and offset + 8 + length <= len(raw), 'Invalid chunk bounds/alignment')
        chunks.append((kind, raw[offset + 8:offset + 8 + length]))
        offset += 8 + length
    require([c[0] for c in chunks] == [0x4E4F534A, 0x004E4942], 'Expected JSON and embedded BIN chunks')
    doc = json.loads(chunks[0][1])
    data = chunks[1][1]
    require(doc['asset']['version'] == '2.0', 'Expected glTF 2.0')
    require(len(doc['buffers']) == 1 and 'uri' not in doc['buffers'][0], 'Buffer must be embedded')
    require(0 <= len(data) - doc['buffers'][0]['byteLength'] <= 3, 'BIN length mismatch')
    return doc, data


def values(doc, data, index):
    require(isinstance(index, int) and 0 <= index < len(doc['accessors']), 'Accessor index out of range')
    acc = doc['accessors'][index]
    require('sparse' not in acc, 'Sparse accessors are outside this authored asset contract')
    view_id = acc['bufferView']
    require(0 <= view_id < len(doc['bufferViews']), 'bufferView index out of range')
    view = doc['bufferViews'][view_id]
    require(view['buffer'] == 0, 'Unexpected external buffer')
    require(acc['componentType'] in COMPONENTS and acc['type'] in DIMENSIONS, 'Unsupported accessor encoding')
    fmt = '<' + COMPONENTS[acc['componentType']] * DIMENSIONS[acc['type']]
    size = struct.calcsize(fmt)
    unit = struct.calcsize('<' + COMPONENTS[acc['componentType']])
    count = acc['count']
    start, local = view.get('byteOffset', 0), acc.get('byteOffset', 0)
    stride = view.get('byteStride', size)
    require(count > 0 and start >= 0 and local >= 0, 'Invalid accessor count/offset')
    require(stride >= size and stride % unit == 0 and (start + local) % unit == 0, 'Accessor alignment/stride')
    require(start + view['byteLength'] <= doc['buffers'][0]['byteLength'], 'View exceeds buffer')
    require(local + (count - 1) * stride + size <= view['byteLength'], 'Accessor exceeds view')
    result = [struct.unpack_from(fmt, data, start + local + i * stride) for i in range(count)]
    require(all(math.isfinite(x) for row in result for x in row), 'Nonfinite accessor values')
    return result


def equivalent(a, b, path, tolerance=2e-5):
    same = max(abs(x-y) for x, y in zip(a, b)) <= tolerance
    return same or (path == 'rotation' and max(abs(x+y) for x, y in zip(a, b)) <= tolerance)


def tracks(doc, data, clip):
    animation = next(a for a in doc['animations'] if a['name'] == clip)
    result = {}
    for channel in animation['channels']:
        require(0 <= channel['sampler'] < len(animation['samplers']), 'Animation sampler index out of range')
        require(0 <= channel['target']['node'] < len(doc['nodes']), 'Animation node index out of range')
        sampler = animation['samplers'][channel['sampler']]
        node = doc['nodes'][channel['target']['node']]
        key = node['name'], channel['target']['path']
        for accessor_id in (sampler['input'], sampler['output']):
            require(0 <= accessor_id < len(doc['accessors']), 'Animation accessor index out of range')
            require(doc['accessors'][accessor_id]['componentType'] == 5126, 'Animation data must be float')
        require(doc['accessors'][sampler['input']]['type'] == 'SCALAR', 'Animation time accessor must be SCALAR')
        expected_type = {'translation': 'VEC3', 'rotation': 'VEC4', 'scale': 'VEC3'}
        require(key[1] in expected_type, 'Only cosmetic TRS tracks expected')
        require(doc['accessors'][sampler['output']]['type'] == expected_type[key[1]], 'Animation output dimensions')
        require(key not in result, f'Duplicate animation channel: {clip}/{key}')
        times, output = values(doc, data, sampler['input']), values(doc, data, sampler['output'])
        if sampler.get('interpolation', 'LINEAR') == 'CUBICSPLINE':
            require(len(output) == len(times) * 3, 'Cubic output count mismatch')
            output = output[1::3]
        else:
            require(sampler.get('interpolation', 'LINEAR') in ('LINEAR', 'STEP'), 'Unsupported interpolation')
            require(len(output) == len(times), 'Animation output count mismatch')
        result[key] = times, output
    return result


class ScarResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.data = load_glb()

    def test_accessor_integrity_and_finite_geometry(self):
        doc, data = self.doc, self.data
        self.assertTrue(doc['accessors'])
        for i in range(len(doc['accessors'])):
            values(doc, data, i)
        triangles = 0
        self.assertTrue(doc['meshes'])
        for mesh in doc['meshes']:
            self.assertTrue(mesh['primitives'])
            for prim in mesh['primitives']:
                self.assertEqual(prim.get('mode', 4), 4)
                attrs = prim['attributes']
                pos, norm = values(doc, data, attrs['POSITION']), values(doc, data, attrs['NORMAL'])
                self.assertEqual(doc['accessors'][attrs['POSITION']]['type'], 'VEC3')
                self.assertEqual(doc['accessors'][attrs['NORMAL']]['type'], 'VEC3')
                self.assertEqual(len(pos), len(norm))
                self.assertTrue(all(abs(math.sqrt(sum(x*x for x in n)) - 1) < .02 for n in norm), 'Normals must be finite unit vectors')
                for accessor in attrs.values():
                    self.assertEqual(len(values(doc, data, accessor)), len(pos))
                index_acc = doc['accessors'][prim['indices']]
                self.assertIn(index_acc['componentType'], (5121, 5123, 5125))
                self.assertEqual(index_acc['type'], 'SCALAR')
                indices = [x[0] for x in values(doc, data, prim['indices'])]
                self.assertTrue(indices)
                self.assertEqual(len(indices) % 3, 0)
                self.assertTrue(all(0 <= i < len(pos) for i in indices))
                triangles += len(indices) // 3
        self.assertGreater(triangles, 0)
        print(f'SCAR_GEOMETRY meshes={len(doc["meshes"])} triangles={triangles} accessors={len(doc["accessors"])}')

    def test_named_hierarchy_and_mesh_modules(self):
        nodes = self.doc['nodes']
        names = [n.get('name', '') for n in nodes]
        self.assertTrue(MODULES <= set(names))
        for name in MODULES:
            self.assertEqual(names.count(name), 1, name)
        parents = {}
        for i, node in enumerate(nodes):
            for key, width in (('translation', 3), ('rotation', 4), ('scale', 3), ('matrix', 16)):
                if key in node:
                    self.assertEqual(len(node[key]), width, f'{node.get("name")}/{key}')
                    self.assertTrue(all(math.isfinite(x) for x in node[key]), 'Nonfinite node transform')
            self.assertTrue(all(x > 0 for x in node.get('scale', (1, 1, 1))),
                            f'{node.get("name")}: authored scale must be positive, never zero; Godot cannot decompose a singular basis')
            for child in node.get('children', []):
                self.assertTrue(0 <= child < len(nodes))
                self.assertNotIn(child, parents, 'A node must not have two parents')
                parents[child] = i
        for i in range(len(nodes)):
            visited = set()
            current = i
            while current in parents:
                self.assertNotIn(current, visited, 'Cyclic node hierarchy')
                visited.add(current)
                current = parents[current]
        visual = names.index('SCAR_Reference_VisualOnly')
        self.assertEqual(parents.get(visual), names.index('WeaponMotion'))
        for name in MODULES - {'SCAR_Reference_VisualOnly', 'WeaponMotion'}:
            pending = [names.index(name)]
            mesh_found = False
            while pending:
                node = nodes[pending.pop()]
                mesh_found |= 'mesh' in node
                pending.extend(node.get('children', []))
            self.assertTrue(mesh_found, f'{name} must control visible mesh geometry')

    def test_all_clips_vary_and_restore_authored_baseline(self):
        doc, data = self.doc, self.data
        names = [a['name'] for a in doc['animations']]
        self.assertEqual(set(names), CLIPS)
        self.assertEqual(len(names), len(CLIPS))
        defaults = {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}
        nodes = {n.get('name'): n for n in doc['nodes']}
        for clip in names:
            channels = tracks(doc, data, clip)
            self.assertTrue(channels, clip)
            changed = False
            for (name, path), (times, output) in channels.items():
                self.assertIn(path, defaults)
                self.assertEqual(times[0], (0.0,))
                self.assertGreater(times[-1][0], 0)
                self.assertTrue(all(a[0] < b[0] for a, b in zip(times, times[1:])))
                baseline = nodes[name].get(path, defaults[path])
                self.assertTrue(equivalent(output[0], baseline, path), f'{clip}/{name}/{path}: initial baseline')
                self.assertTrue(equivalent(output[-1], baseline, path), f'{clip}/{name}/{path}: final baseline')
                changed |= any(not equivalent(v, output[0], path) for v in output[1:])
                if path == 'scale':
                    self.assertTrue(all(all(x > 0 for x in row) for row in output), 'No singular cosmetic scales')
                if path == 'rotation':
                    self.assertTrue(all(abs(sum(x*x for x in row)-1) < .002 for row in output))
            self.assertTrue(changed, f'Clip is constant: {clip}')

    def test_magazine_removal_casing_visibility_and_articulation(self):
        doc, data = self.doc, self.data
        reload_tracks = tracks(doc, data, 'reload')
        positions = reload_tracks['MagazineModule', 'translation'][1]
        self.assertGreater(positions[0][1] - min(v[1] for v in positions), .10, 'Magazine must visibly leave its seat')
        fire = tracks(doc, data, 'fire')
        scales = fire['EjectedCasing', 'scale'][1]
        self.assertTrue(all(0 < x <= 1e-4 for x in scales[0]))
        self.assertTrue(any(min(row) > .5 for row in scales), 'Casing becomes visible')
        self.assertTrue(all(0 < x <= 1e-4 for x in scales[-1]))
        for clip, node, path in [('fire', 'EjectedCasing', 'translation'), ('fire', 'TriggerPivot', 'rotation'),
                                 ('rack', 'ChargingHandleModule', 'translation'), ('fold_stock', 'StockPivot', 'rotation')]:
            output = tracks(doc, data, clip)[node, path][1]
            self.assertTrue(any(not equivalent(v, output[0], path) for v in output[1:]), f'{clip}/{node} must move')


def studio(godot, check_only=False):
    scratch = Path('C:/Users/Freds/AppData/Local/hermes/cache/scratch')
    scratch.mkdir(parents=True, exist_ok=True)
    isolated = Path(tempfile.mkdtemp(prefix='scar-studio-', dir=scratch))
    (isolated / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="SCAR isolated asset studio"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n', encoding='utf-8')
    shutil.copy2(ROOT / 'ferramentas/capture_scar_reference.gd', isolated / 'capture_scar_reference.gd')
    cmd = [godot, '--path', str(isolated), '--audio-driver', 'Dummy', '--rendering-method', 'gl_compatibility', '--script', 'res://capture_scar_reference.gd']
    output = ROOT / 'output/scar-reference'
    env = dict(os.environ, PROP_MODEL_PATH=str(ASSET), PROP_CAPTURE_DIR=str(output))
    if check_only:
        cmd += ['--headless', '--check-only']
    else:
        output.mkdir(parents=True, exist_ok=True)
        cmd += ['--resolution', '1400x800']
    try:
        run = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=360)
    except subprocess.TimeoutExpired as error:
        print(f'SCAR_STUDIO_BLOCKED timeout: {error}')
        return 1
    log = run.stdout + run.stderr
    (isolated / 'godot.log').write_text(log, encoding='utf-8')
    print(log)
    print(f'SCAR_STUDIO_LOG {isolated / "godot.log"}')
    if run.returncode or any(marker in log for marker in ('SCRIPT ERROR:', 'ERROR:', 'Parse Error')):
        return 1
    if not check_only:
        marker = 'SCAR_CAPTURE_RESULT '
        reports = [json.loads(line.split(marker, 1)[1]) for line in log.splitlines() if line.startswith(marker)]
        require(len(reports) == 1, 'Missing/duplicate capture result')
        report = reports[0]
        require(report['checks'] > 0 and not report['failures'], 'Failed/empty runtime checks')
        require(report['sha256'] == hashlib.sha256(ASSET.read_bytes()).hexdigest(), 'Capture/source hash mismatch')
        stored = json.loads((output / 'godot-capture.json').read_text(encoding='utf-8'))
        require(stored == report, 'Capture report mismatch')
        for sequence in report['sequences']:
            frames = [Path(sequence['directory']) / f'frame-{i:04d}.png' for i in range(sequence['frames'])]
            require(all(p.is_file() and p.stat().st_size > 1000 for p in frames), 'Missing/empty animation frame')
            require(len({hashlib.sha256(p.read_bytes()).hexdigest() for p in frames}) > 1, 'Rendered animation is frozen')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', action='store_true')
    parser.add_argument('--check-script', action='store_true')
    parser.add_argument('--godot', default=os.environ.get('GODOT_EXE', 'C:/Program Files (x86)/Steam/steamapps/common/Godot Engine/godot.windows.opt.tools.64.exe'))
    args = parser.parse_args()
    if args.check_script:
        return studio(args.godot, check_only=True)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ScarResourceTests))
    print(f'SCAR_ASSET_RESULT tests={result.testsRun} failures={len(result.failures)} errors={len(result.errors)}')
    if not result.wasSuccessful() or result.testsRun == 0:
        return 1
    return studio(args.godot) if args.capture else 0


if __name__ == '__main__':
    raise SystemExit(main())
