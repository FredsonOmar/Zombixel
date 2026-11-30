"""Specific exported contact graph, with independent negative mutations."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('_washhouse_support_reader', HERE / 'test_assets.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
TOL = .001


def run(path):
    path = Path(path)
    result = {'passed': False, 'sha256': None, 'tests': 0, 'checks': [], 'errors': [],
              'tolerance_m': TOL, 'limitations': ['Triangle contact does not certify stability; faucet attachment is sampled on its center axis.']}
    def record(label, fn):
        result['tests'] += 1
        try:
            result['checks'].append({'label': label, 'measurement': fn()})
        except Exception as exc:
            result['errors'].append(label + ': ' + str(exc))
    try:
        result['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        reader = v.module.Audit(path)
        report = reader.run()
        v.require(not report['errors'], str(report['errors']))
        objects = v.extract(reader)
        def select(prefix):
            return [o for o in objects if o['name'].startswith(prefix)]
        walls, paving = select('Backsplash comum'), select('Piso ')
        boards, floors, taps = select('Esfregador inclinado'), select('Fundo tanque'), select('Torneira suporte')
        v.require(len(walls) == len(paving) == 1 and len(boards) == len(floors) == len(taps) == 4,
                  'expected one backsplash and paving, four boards, basin floors and faucet supports; got ' +
                  str(tuple(map(len, (walls, paving, boards, floors, taps)))))
        wall = walls[0]
        def x_center(obj):
            pts = obj['tri'].reshape(-1, 3)
            return (pts[:, 0].min() + pts[:, 0].max()) / 2
        floors.sort(key=x_center)
        boards.sort(key=x_center)
        taps.sort(key=x_center)
        def bottom_contact(piece, support):
            found, total = v.contact_probe(piece, support['tri'])
            v.require(found > 0, f'no bottom contact within 1 mm ({total} bottom triangles)')
            empty, _ = v.contact_probe(piece, np.empty((0, 3, 3)))
            raised, _ = v.contact_probe(dict(piece, tri=piece['tri'] + [0, .002, 0]), support['tri'])
            v.require(empty == 0 and raised == 0, 'support removal or 2 mm lift survived')
            return {'contact_bottom_triangles': found, 'bottom_triangles': total,
                    'support_removed_rejected': True, 'lift_2mm_rejected': True}
        record('backsplash to paving', lambda: bottom_contact(wall, paving[0]))
        for i, (board, floor, tap) in enumerate(zip(boards, floors, taps), 1):
            def board_contact(board=board, floor=floor):
                v.require(abs(x_center(board)-x_center(floor)) < .02, 'board not assigned to its basin')
                return bottom_contact(board, floor)
            record(f'basin {i} scrubber to own floor', board_contact)
            def tap_contact(tap=tap, floor=floor):
                v.require(abs(x_center(tap)-x_center(floor)) < .02, 'faucet not assigned to its basin')
                # Swap Y and Z to intersect triangles along the faucet axis.
                def attached(t, w):
                    pts = t['tri'].reshape(-1, 3)
                    x = (pts[:, 0].min()+pts[:, 0].max())/2
                    y = (pts[:, 1].min()+pts[:, 1].max())/2
                    th = v.hits_y(x, y, t['tri'][:, :, [0, 2, 1]])
                    wh = v.hits_y(x, y, w[:, :, [0, 2, 1]])
                    if not len(th) or not len(wh):
                        return False
                    return min(th) <= max(wh)+TOL and max(th) >= min(wh)-TOL
                v.require(attached(tap, wall['tri']), 'faucet axis misses backsplash')
                moved = dict(tap, tri=tap['tri'] + [0, 0, .05])
                v.require(not attached(moved, wall['tri']) and not attached(tap, np.empty((0, 3, 3))),
                          'wall removal or 50 mm forward shift survived')
                return {'wall_removed_rejected': True, 'forward_shift_50mm_rejected': True}
            record(f'basin {i} faucet to backsplash', tap_contact)
    except Exception as exc:
        result['errors'].append('audit aborted: ' + str(exc))
    result['passed'] = not result['errors'] and result['tests'] == 9
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    args = parser.parse_args()
    result = run(Path(args.model))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    raise SystemExit(0 if result['passed'] else 1)
