#!/usr/bin/env python3
"""Sample the exported billboard, in metres and z-up. JSON on stdout.

python ferramentas/roadside_billboard/test_assets.py --model PATH
Finite surface samples are not a structural or collision certification.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'output/roadside-billboard/round-a/painel_publicitario.glb'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gantry = load('billboard_extract', ROOT / 'ferramentas/industrial_gantry_crane/validation.py')
common = load('billboard_geometry', ROOT / 'ferramentas/cemetery_columbarium/test_assets.py')

REQUIRED = ('Footing_L', 'Footing_R', 'Plate_L', 'Plate_R', 'Post_L', 'Post_R',
            'Rail_top', 'Rail_bottom', 'Panel', 'Stiff_L', 'Stiff_R',
            'Stiff_Center', 'Frame_left', 'Frame_right', 'Bolts')
EDGES = [(f'Plate_{s}', f'Footing_{s}') for s in ('L', 'R')]
EDGES += [(f'Post_{s}', f'Plate_{s}') for s in ('L', 'R')]
EDGES += [(f'Post_{s}', f'Rail_{r}') for s in ('L', 'R') for r in ('top', 'bottom')]
EDGES += [('Panel', f'Rail_{r}') for r in ('top', 'bottom')]
EDGES += [(f'Stiff_{s}', f'Rail_{r}') for s in ('L', 'R', 'Center') for r in ('top', 'bottom')]
EDGES += [(f'Stiff_{s}', 'Panel') for s in ('L', 'R', 'Center')]
EDGES += [(f'Frame_{s}', f'Rail_{r}') for s in ('left', 'right') for r in ('top', 'bottom')]


def check_names(reader, objects):
    nodes = reader.doc.get('nodes', [])
    seen = set()
    names = []
    def visit(i):
        if i in seen or not isinstance(i, int) or i < 0 or i >= len(nodes):
            raise ValueError('invalid, cyclic, or multiply-parented scene node')
        seen.add(i)
        node = nodes[i]
        if 'mesh' in node:
            names.append(node.get('name', ''))
        for child in node.get('children', []):
            visit(child)
    for i in reader.doc['scenes'][reader.doc.get('scene', 0)].get('nodes', []):
        visit(i)
    duplicates = sorted({n for n in names if names.count(n) > 1})
    missing = sorted(set(REQUIRED) - set(names))
    if duplicates or missing or len(objects) != len(names):
        raise ValueError(f'component identity: missing={missing}, duplicate={duplicates}')


def convert(objects):
    out = {}
    for name, obj in objects.items():
        tri = np.asarray(obj['triangles'], dtype=float)
        if tri.ndim != 3 or tri.shape[1:] != (3, 3) or not len(tri) or not np.isfinite(tri).all():
            raise ValueError(f'{name}: empty, malformed, or non-finite triangles')
        area = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)
        if np.any(area <= 1e-10):
            raise ValueError(f'{name}: degenerate triangles')
        out[name] = {'name': name, 'tri': tri}
    return out


def edge(scene, a, b):
    if a not in scene or b not in scene:
        return None
    return common.pair_contact(scene[a], scene[b])['contact']


def run(path):
    report = {'model': str(path), 'passed': False, 'sha256': None, 'errors': [],
              'limitations': ['Contacts sample a 5x5 grid of real triangle projections with 0.5 mm endpoint tolerance; they are not exhaustive or proof of stability.',
              'Topology welds vertices at 1 micrometre; self-intersections are not checked.',
              'Fasteners are cosmetic surface heads, not through-bolts; UVs/runtime tangent generation, physical engineering and engine import are not certified.']}
    try:
        report['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        reader, raw = gantry.extract(path)
        check_names(reader, raw)
        scene = convert(raw)
        # Audit parser primitives without Audit.run(), whose path formatting assumes
        # the model is inside the project; --model also accepts external paths.
        for i in range(len(reader.accessors)):
            reader.accessor(i)
        for mi, mesh in enumerate(reader.doc.get('meshes', [])):
            for pi, primitive in enumerate(mesh.get('primitives', [])):
                reader.primitive(primitive, f'mesh {mi} primitive {pi}')
        if reader.errors:
            report['errors'].extend(reader.errors)
        report['parser_warnings'] = reader.warnings
        report['components'] = sorted(scene)
        # Expected envelopes in the builder's z-up coordinates. Frames and bolts
        # are intentionally excluded because their dimensions were not specified.
        expected = {}
        for side, x in (('L', -1.9), ('R', 1.9)):
            expected[f'Footing_{side}'] = ((x, .35, .225), (.85, .8, .45))
            expected[f'Plate_{side}'] = ((x, .35, .49), (.56, .55, .08))
            expected[f'Post_{side}'] = ((x, .35, 2.69), (.22, .22, 4.32))
        for rail, z in (('top', 4.85), ('bottom', 2.15)):
            expected[f'Rail_{rail}'] = ((0, .14, z), (6, .20, .16))
        expected['Panel'] = ((0, 0, 3.5), (5.85, .08, 2.55))
        for side, x in (('L', -2.5), ('Center', 0), ('R', 2.5)):
            expected[f'Stiff_{side}'] = ((x, .14, 3.5), (.12, .20, 2.54))
        report['envelopes'] = {}
        for name, (center, size) in expected.items():
            tri = scene[name]['tri']; lo = tri.min(axis=(0, 1)); hi = tri.max(axis=(0, 1))
            ok = bool(np.all(np.abs((lo + hi)/2 - center) <= .02) and np.all(np.abs(hi - lo - size) <= .02))
            report['envelopes'][name] = {'min': lo.tolist(), 'max': hi.tolist(), 'passed': ok, 'tolerance_m': .02}
            if not ok:
                report['errors'].append(f'{name}: unexpected bounding envelope')
        topo = [common.topology(obj) for obj in scene.values()]
        report['topology'] = topo
        if not all(item['passed'] for item in topo):
            report['errors'].append('One or more mesh shells are open, nonmanifold, inconsistently oriented, or lack positive signed volume')
        contacts = []
        for a, b in EDGES:
            contact = edge(scene, a, b)
            row = {'piece': a, 'support': b, 'contact': contact,
                   'remove_support_detected': None, 'move_2mm_detected': None}
            if contact:
                removed = dict(scene); del removed[b]
                row['remove_support_detected'] = edge(removed, a, b) is None
                moved = dict(scene); moved[a] = dict(scene[a])
                axis = contact['axis']
                delta = np.zeros(3)
                delta[axis] = .002 if scene[a]['tri'][:, :, axis].mean() >= scene[b]['tri'][:, :, axis].mean() else -.002
                moved[a]['tri'] = scene[a]['tri'] + delta
                row['move_2mm_detected'] = edge(moved, a, b) is None
            if not contact or row['remove_support_detected'] is not True or row['move_2mm_detected'] is not True:
                report['errors'].append(f'contact or mutation control failed: {a} / {b}')
            contacts.append(row)
        report['contact_graph'] = contacts
        # Blank cannot pass the exact same component predicate as the real asset.
        try:
            blank = copy.copy(reader); blank.doc = {'nodes': [], 'scenes': [{'nodes': []}]}
            check_names(blank, {})
            blank_detected = False
        except ValueError:
            blank_detected = True
        report['blank_scene_rejected'] = blank_detected
        if not blank_detected:
            report['errors'].append('blank negative control escaped')
        for side in ('L','R'):
            if abs(scene['Footing_'+side]['tri'][:,:,2].min()) > .001:
                report['errors'].append('Footing not at ground: '+side)
        report['tests'] = len(expected) + len(topo) + len(contacts)*3 + 3
        report['measurements'] = {'contact_tolerance_m': .0005, 'contact_edges':len(contacts), 'ground_z_m':0, 'triangles':sum(len(v['tri']) for v in scene.values())}
        supplement = load('billboard_full_joints', Path(__file__).parent/'test_joints.py').run(path)
        report['joint_supplement'] = supplement
        report['tests'] += supplement['tests']
        if not supplement['passed'] or supplement['sha256'] != report['sha256']:
            report['errors'].append('Current-hash joint supplement failed: '+str(supplement['errors']))
        report['passed'] = not report['errors']
    except Exception as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path, default=DEFAULT)
    args = parser.parse_args()
    result = run(args.model)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
