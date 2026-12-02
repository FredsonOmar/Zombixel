"""Independent finite vertical-ray inspection of the dry annular basin interior.
Source coordinates are Z-up metres. This does not certify the entire cavity or physics.
No generation, publication, engine launch, or shared-file edits.
"""
from pathlib import Path
import argparse
import json
import numpy as np
import acceptance as a


def first_height(meshes, x, y):
    origin = np.array([x, y, 3.0])
    direction = np.array([0.0, 0.0, -1.0])
    hits = []
    for name, triangles in meshes.items():
        e1 = triangles[:, 1] - triangles[:, 0]
        e2 = triangles[:, 2] - triangles[:, 0]
        h = np.cross(np.broadcast_to(direction, e2.shape), e2)
        det = np.einsum('ij,ij->i', e1, h)
        valid = np.abs(det) > 1e-10
        inv = np.divide(1.0, det, out=np.zeros_like(det), where=valid)
        s = origin - triangles[:, 0]
        u = inv * np.einsum('ij,ij->i', s, h)
        q = np.cross(s, e1)
        v = inv * (q @ direction)
        distance = inv * np.einsum('ij,ij->i', e2, q)
        keep = valid & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9) & (distance > 1e-8)
        if keep.any():
            d = float(distance[keep].min())
            hits.append((d, name))
    if not hits:
        return None
    distance, name = min(hits)
    return {'part': name, 'height_m': float(origin[2]-distance)}


def samples():
    # Avoid the prescribed X-aligned narrow beam and the central support.
    # Every point remains well inside the nominal radius-2.7 inner wall.
    result = []
    for radius in (0.8, 1.3, 1.9, 2.4):
        for i in range(32):
            angle = (i+0.5)*2*np.pi/32
            x, y = radius*np.cos(angle), radius*np.sin(angle)
            if abs(y) > 0.4:
                result.append((float(x), float(y)))
    return result


def inspect(meshes, ground):
    rows = []
    for x, y in samples():
        hit = first_height(meshes, x, y)
        passed = hit is not None and hit['part'] in ground and abs(hit['height_m']-0.2) <= a.T
        rows.append({'xy_m': [x, y], 'first_hit': hit, 'passed': bool(passed)})
    return {'passed': bool(rows) and all(r['passed'] for r in rows), 'rays': rows}


def evaluate(model, spec):
    raw, parts, _ = a.reader.load(model)
    meshes = {k: v[0][:, :, [0, 2, 1]]*np.array([1, -1, 1]) for k, v in parts.items()}
    ground = set(spec['ground_parts'])
    baseline = inspect(meshes, ground)
    cap = a.box([-2.6, -2.6, 1.5], [2.6, 2.6, 1.55])
    lid = inspect({**meshes, '__negative_test_lid__': cap}, ground)
    no_floor = inspect({k: v for k, v in meshes.items() if k not in ground}, ground)
    x, y = samples()[0]
    blocker = a.box([x-.03, y-.03, .4], [x+.03, y+.03, .6])
    obstruction = inspect({**meshes, '__negative_local_blocker__': blocker}, ground)
    off = inspect({**meshes, '__negative_local_blocker__': blocker+np.array([20, 0, 0])}, ground)
    controls = {'lid_rejected': not lid['passed'], 'floor_removed_rejected': not no_floor['passed'],
                'local_obstruction_rejected': not obstruction['passed'], 'blocker_moved_out_green': off['passed']}
    return {'passed': baseline['passed'] and all(controls.values()), 'sha256': a.sha(model),
            'sample_count': len(baseline['rays']), 'floor_top_nominal_m': .2, 'tolerance_m': a.T,
            'samples': baseline['rays'], 'negative_controls': controls,
            'limits': 'Finite rays inspect exposed floor away from the narrow beam and central support; whole surfaces and contact regions are separate acceptance gates.',
            'dependencies': {**a.dependencies(), str(Path(__file__).relative_to(a.ROOT).as_posix()): a.sha(Path(__file__))}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    args = ap.parse_args()
    claim = a.guard()
    model, report = args.model.resolve(), args.report.resolve()
    if not model.is_relative_to(a.OUT.resolve()) or not report.is_relative_to(a.OUT.resolve()):
        raise ValueError('Outside owned staging')
    if model.is_symlink() or report.is_symlink() or report.exists():
        raise ValueError('Unexpected link or existing report')
    spec = json.loads((a.SOURCE/'specification.json').read_text(encoding='utf8'))
    result = evaluate(model, spec)
    assert a.guard() == claim
    with report.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False, default=a.encode)
    print(json.dumps({k: result[k] for k in ('passed', 'sha256', 'sample_count', 'negative_controls')}, default=a.encode))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
