"""Independent GLB triangle audit, not structural or collision certification.

Run in Mixar: mixar -b --python-exit-code 1 --python geometry.py -- MODEL.glb
Also works in Python with numpy. JSON is printed to stdout; no files are written.
Coordinates are glTF world coordinates, Y up. Contact is surface intersection or
vertex-to-triangle distance <= 0.01 m; this is not a full interface-area test.
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOL = 0.01
GROUND_TOL = 0.01
spec = importlib.util.spec_from_file_location('solar_triangle_helper', ROOT / 'ferramentas/industrial_pipe_rack/geometry.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def validate(meshes, controls=True):
    errors = []
    measures = {'contacts': [], 'foundations': [], 'negative_controls': []}
    def check(ok, message):
        if not ok:
            errors.append(message)
    required = ([f'panel_{i}' for i in range(4)] +
                [f'frame_{i}_{s}' for i in range(4) for s in ('left', 'right', 'top', 'bottom')] +
                [f'{part}_{i}_{s}' for part in ('base', 'leg') for i in range(3) for s in ('front', 'back')] +
                [f'rail_{s}' for s in ('front', 'back')] + [f'brace_{i}' for i in range(3)])
    missing = [n for n in required if n not in meshes]
    check(not missing, 'missing required mesh nodes: ' + ', '.join(missing))
    grids = []
    for i in range(4):
        pattern = re.compile(rf'cell_{i}_(\d+)_(\d+)$')
        cells = [(int(m.group(1)), int(m.group(2)), n) for n in meshes if (m := pattern.fullmatch(n))]
        coords = {(r, c) for r, c, _ in cells}
        if coords:
            rows, cols = max(r for r, _ in coords) + 1, max(c for _, c in coords) + 1
            check(rows >= 2 and cols >= 2 and len(coords) == rows * cols and len(coords) == len(cells), f'panel {i}: cells must be a contiguous zero-based grid at least 2x2')
            grids.append((rows, cols))
        else:
            check(False, f'panel {i}: no named cells')
        for _, _, n in cells:
            required.append(n)
    check(len(grids) == 4 and len(set(grids)) == 1, 'four identical cell grid dimensions required')
    for name in required:
        if name not in meshes:
            continue
        t = np.asarray(meshes[name])
        if t.ndim != 3 or t.shape[1:] != (3, 3) or not len(t) or not np.isfinite(t).all():
            errors.append('invalid triangles: ' + name)
            continue
        area2 = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)
        check(bool(np.all(area2 > 1e-12)), 'degenerate triangle: ' + name)
    if errors:
        return {'ok': False, 'errors': errors, 'measures': measures, 'grid_dimensions': grids}

    pairs = []
    for i in range(4):
        panel = f'panel_{i}'
        pairs += [(panel, f'frame_{i}_{s}', 'panel-frame') for s in ('left', 'right', 'top', 'bottom')]
        pairs += [(panel, n, 'panel-cell') for n in meshes if re.fullmatch(rf'cell_{i}_\d+_\d+', n)]
        pairs += [(panel, f'rail_{s}', 'panel-rail') for s in ('front', 'back')]
    for i in range(3):
        for s in ('front', 'back'):
            pairs += [(f'base_{i}_{s}', f'leg_{i}_{s}', 'base-leg'),
                      (f'leg_{i}_{s}', f'rail_{s}', 'leg-rail'),
                      (f'brace_{i}', f'leg_{i}_{s}', 'brace-leg')]
            base = meshes[f'base_{i}_{s}']
            low = float(base[:, :, 1].min())
            measures['foundations'].append({'name': f'base_{i}_{s}', 'minimum_y': low})
            check(abs(low) <= GROUND_TOL, f'foundation datum base_{i}_{s}: {low}')
    for a, b, role in pairs:
        result = g.surface_contact(meshes[a], meshes[b], TOL)
        measures['contacts'].append({'a': a, 'b': b, 'role': role, **result})
        check(result['contact'], f'{role}: no surface contact {a} / {b}')
        if controls:
            # Translation beyond both world AABBs guarantees separation even for long rails.
            shift = float(np.ptp(np.concatenate((meshes[a], meshes[b]))[:, :, 0]) + 1.0)
            moved = meshes[a] + np.array([shift, 0., 0.])
            control = g.surface_contact(moved, meshes[b], TOL)
            rejected = not control['contact']
            measures['negative_controls'].append({'a': a, 'b': b, 'role': role, 'translation_x': shift, 'separated_rejected': rejected})
            check(rejected, f'negative control failed: {a} / {b}')
    return {'ok': not errors, 'errors': errors, 'measures': measures, 'grid_dimensions': grids}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) != 1:
        print(json.dumps({'ok': False, 'errors': ['supply exactly one GLB path after --']}))
        return 2
    path = Path(args[0]).resolve()
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        meshes = g.load_triangles(path)
        result = validate(meshes)
        result.update({'model': str(path), 'sha256': digest, 'mesh_nodes': len(meshes),
                       'tolerance_m': TOL, 'ground_tolerance_m': GROUND_TOL,
                       'limitations': ['finite vertex proximity and triangle-edge intersection; no interface area, penetration depth, structural, collision, material, appearance or engine certification', 'ground check is minimum Y datum only; no footprint coverage proof']})
    except Exception as exc:
        result = {'ok': False, 'model': str(path), 'errors': [f'{type(exc).__name__}: {exc}']}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
