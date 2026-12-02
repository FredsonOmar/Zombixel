"""Independent offline parcel locker geometry audit. glTF axes X width, Y up, Z depth.
Run: python -B ferramentas/urban_parcel_locker_bank/geometry.py [MODEL] [--report PATH]
Checks exported triangles only; finite sampling does not establish physics or appearance.
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/urban-parcel-locker-bank/locker_a.glb'
REPORT = ROOT / 'output/urban-parcel-locker-bank/geometry-report.json'
TOL = 0.00002
spec = importlib.util.spec_from_file_location('court_geometry', ROOT / 'ferramentas/outdoor_volleyball_court/geometry.py')
court = importlib.util.module_from_spec(spec)
spec.loader.exec_module(court)
DOORS = [f'door_{c}_{r}' for c, count in enumerate((3, 2, 4)) for r in range(count)]
FRAME = ['plinth', 'back', 'left', 'right', 'top', 'bottom']
NAMES = FRAME + DOORS + [f'{prefix}_{d[5:]}' for d in DOORS for prefix in ('pull', 'pad')]


def validate(meshes):
    errors = []
    data = {'boxes': {}, 'interfaces': [], 'volume_overlaps': [], 'same_direction_coplanar': [], 'gap_samples': []}
    def check(ok, message):
        if not ok:
            errors.append(message)
    check(set(meshes) == set(NAMES), f'inventory mismatch: missing={sorted(set(NAMES)-set(meshes))}, extra={sorted(set(meshes)-set(NAMES))}')
    info = {}
    for name, tri in meshes.items():
        try:
            lo, hi, volume = court.box_info(tri, TOL)
            info[name] = (lo, hi)
            data['boxes'][name] = {'min': lo.tolist(), 'max': hi.tolist(), 'signed_volume': volume}
        except (ValueError, TypeError) as exc:
            errors.append(f'{name}: {exc}')
    if set(info) != set(NAMES):
        return {'passed': False, 'errors': errors, 'measurements': data}
    check(abs(info['plinth'][0][1]) <= TOL, 'plinth ground datum Y=0')
    for a, b in itertools.combinations(NAMES, 2):
        al, ah = info[a]; bl, bh = info[b]
        overlap = np.minimum(ah, bh) - np.maximum(al, bl)
        if np.all(overlap > TOL):
            data['volume_overlaps'].append([a, b, overlap.tolist()])
        for axis in range(3):
            other = [k for k in range(3) if k != axis]
            if all(overlap[k] > TOL for k in other):
                for face, aa, bb in [('min', al[axis], bl[axis]), ('max', ah[axis], bh[axis])]:
                    if abs(aa-bb) <= TOL:
                        data['same_direction_coplanar'].append([a, b, axis, face])
    check(not data['volume_overlaps'], 'positive-volume intersections exceed tolerance')
    check(not data['same_direction_coplanar'], 'same-direction coplanar surfaces overlap')
    # Full-footprint attachment: choose the appropriate Z-facing side based on
    # actual centres, never accept overlap as support.
    def full(a, b):
        al, ah = info[a]; bl, bh = info[b]
        sign = 1 if (al[2]+ah[2]) > (bl[2]+bh[2]) else -1
        ok = court.contact(meshes[a], meshes[b], 2, sign, TOL)
        data['interfaces'].append({'part': a, 'support': b, 'axis': 2, 'sign': sign, 'full_footprint': True, 'passed': bool(ok)})
        check(ok, f'attachment missing, buried or overhanging: {a}/{b}')
    for d in DOORS:
        full(d, 'back')
        full('pull_'+d[5:], d)
        full('pad_'+d[5:], d)
    # Frame graph: triangle-verified face contact on overlapping footprint; no
    # whole-footprint requirement because perpendicular panels meet at edges.
    graph = {n: set() for n in FRAME}
    for a, b in itertools.combinations(FRAME, 2):
        al, ah = info[a]; bl, bh = info[b]
        for axis in range(3):
            other = [k for k in range(3) if k != axis]
            lo = np.maximum(al, bl); hi = np.minimum(ah, bh)
            if any(hi[k]-lo[k] <= TOL for k in other):
                continue
            for av, bv in ((ah[axis], bl[axis]), (al[axis], bh[axis])):
                if abs(av-bv) > TOL:
                    continue
                samples = []
                for u, v in itertools.product((.2, .5, .8), repeat=2):
                    p = [lo[k]+f*(hi[k]-lo[k]) for k, f in zip(other, (u, v))]
                    x = court.line_hits(meshes[a], *p, axis=axis)
                    y = court.line_hits(meshes[b], *p, axis=axis)
                    samples.append(any(abs(i-av)<=TOL for i in x) and any(abs(i-bv)<=TOL for i in y))
                ok = all(samples)
                data['interfaces'].append({'part': a, 'support': b, 'axis': axis, 'gap': float(abs(av-bv)), 'samples': len(samples), 'passed': bool(ok)})
                if ok:
                    graph[a].add(b); graph[b].add(a)
    connected = {'plinth'}
    for _ in FRAME:
        connected |= set().union(*(graph[n] for n in connected))
    check(connected == set(FRAME), f'frame disconnected from plinth: {sorted(set(FRAME)-connected)}')
    # Vertical and horizontal seams: sample finite segments at door depth only,
    # excluding backing; report gap width and actual triangle hit results.
    for a, b in itertools.combinations(DOORS, 2):
        al, ah = info[a]; bl, bh = info[b]
        for axis in (0, 1):
            cross = 1-axis
            low, high = max(al[cross], bl[cross]), min(ah[cross], bh[cross])
            zlo, zhi = max(al[2], bl[2]), min(ah[2], bh[2])
            first, second = (a, b) if al[axis] < bl[axis] else (b, a)
            gap = info[second][0][axis]-info[first][1][axis]
            if high-low <= TOL or zhi-zlo <= 2*TOL or gap <= TOL:
                continue
            # Only adjacent doors: another door in the strip would be hit.
            p = np.zeros(3); p[axis] = (info[first][1][axis]+info[second][0][axis])/2; p[2] = (zlo+zhi)/2
            hits = []
            for f in (.2, .5, .8):
                p[cross] = low+f*(high-low)
                hits.append(any(court.finite_hit(meshes[n], 2, p, zlo, zhi, TOL) for n in NAMES))
            data['gap_samples'].append({'doors': [first, second], 'axis': axis, 'width': float(gap), 'blocked_samples': sum(hits)})
    # Ensure each column has distinct rows with an actual sampled vertical seam.
    for c, count in enumerate((3, 2, 4)):
        for r in range(count-1):
            pair = {f'door_{c}_{r}', f'door_{c}_{r+1}'}
            seams = [s for s in data['gap_samples'] if set(s['doors']) == pair and s['axis'] == 1]
            check(bool(seams) and all(s['blocked_samples'] == 0 for s in seams), f'door seam missing or blocked: {sorted(pair)}')
    return {'passed': not errors, 'errors': errors, 'measurements': data}


def mutation_tests(meshes):
    tests = []
    def run(label, change):
        altered = {k: np.array(v, copy=True) for k, v in meshes.items()}
        change(altered)
        result = validate(altered)
        tests.append({'name': label, 'detected': not result['passed'], 'errors': result['errors']})
    def shift(m, name, vec):
        m[name] += np.array(vec)
    run('separate_back_support', lambda m: shift(m, 'back', [0, 0, 1]))
    run('separate_door_support_for_hardware', lambda m: shift(m, DOORS[0], [0, 0, 1]))
    for label, amount in [('separate_door', .001), ('bury_door', -.001)]:
        al, ah, _ = court.box_info(meshes[DOORS[0]], TOL); bl, bh, _ = court.box_info(meshes['back'], TOL)
        direction = 1 if al[2]+ah[2] > bl[2]+bh[2] else -1
        run(label, lambda m, amount=amount: shift(m, DOORS[0], [0, 0, direction*amount]))
    run('raise_entire_assembly', lambda m: [shift(m, n, [0, .001, 0]) for n in m])
    run('duplicate_box', lambda m: m.__setitem__(DOORS[1], m[DOORS[0]].copy()))
    run('partial_box_overlap', lambda m: m.__setitem__(DOORS[1], m[DOORS[0]].copy()+np.array([.01, 0, 0])))
    return tests


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('model', nargs='?', type=Path, default=MODEL); ap.add_argument('--report', type=Path, default=REPORT); args = ap.parse_args()
    claim = json.loads((ROOT/'ferramentas/urban_parcel_locker_bank/ownership.json').read_text(encoding='utf-8'))
    if claim.get('owner') != 'fountain-follow-on-parcel-lockers' or claim.get('id') != 'urban_parcel_locker_bank':
        raise RuntimeError('ownership claim mismatch; refusing report write')
    result = {'passed': False, 'model': str(args.model), 'tolerance_m': TOL, 'limitations': 'Axis-aligned closed boxes only; face rays and seam clearance are sampled; no engine, physics, structural or visual approval.'}
    try:
        raw = args.model.read_bytes(); result['model_sha256'] = hashlib.sha256(raw).hexdigest()
        meshes = court.load_triangles(args.model)
        result.update(validate(meshes))
        if result['passed']:
            result['mutation_tests'] = mutation_tests(meshes)
            if not all(t['detected'] for t in result['mutation_tests']):
                result['passed'] = False; result['errors'].append('mutation control not detected')
        else:
            result['mutation_tests'] = []
    except Exception as exc:
        result['errors'] = [f'{type(exc).__name__}: {exc}']; result['mutation_tests'] = []
    result['validator_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    args.report.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'passed': result['passed'], 'errors': result.get('errors', []), 'report': str(args.report)}))
    return 0 if result['passed'] else 1

if __name__ == '__main__':
    sys.exit(main())
