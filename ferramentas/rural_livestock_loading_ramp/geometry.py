"""Read-only, triangle-sampled ramp audit. Usage: python -B geometry.py [candidate.glb].

World axes: glTF X length, Y height, Z width. Tolerances and finite
sampling are inspection criteria, not collision or structural certification.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'output/rural-livestock-loading-ramp/candidate.glb'


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_triangles(path):
    """Read active-scene meshes with complete parent transforms and actual indices."""
    parser = _module('ramp_glb_parser', ROOT / 'ferramentas/fuel_station/validate.py')
    helper = _module('ramp_transform_helper', ROOT / 'ferramentas/neighborhood_garage_row/audit_export.py')
    audit = parser.Audit(Path(path))
    result = audit.run()
    if result['errors']:
        raise ValueError('GLB errors: ' + repr(result['errors']))
    doc = audit.doc
    meshes, seen = {}, set()
    def visit(i, parent):
        if i in seen:
            raise ValueError('cyclic or multiply parented node')
        seen.add(i)
        n = doc['nodes'][i]
        world = parent @ helper.local_matrix(n)
        if not np.isfinite(world).all():
            raise ValueError('non-finite transform')
        if 'mesh' in n:
            name = n.get('name', '')
            if not name or name in meshes:
                raise ValueError('missing or duplicate mesh node name: ' + name)
            parts = []
            for prim in doc['meshes'][n['mesh']]['primitives']:
                if prim.get('mode', 4) != 4:
                    raise ValueError('non-triangle primitive: ' + name)
                points = np.asarray(audit.accessor(prim['attributes']['POSITION'])[1], dtype=float)
                points = points @ world[:3, :3].T + world[:3, 3]
                indices = np.asarray(audit.accessor(prim['indices'])[1] if 'indices' in prim else np.arange(len(points)), dtype=int).reshape(-1, 3)
                parts.append(points[indices])
            meshes[name] = np.concatenate(parts)
        for child in n.get('children', []):
            visit(child, world)
    for node in doc['scenes'][doc.get('scene', 0)]['nodes']:
        visit(node, np.eye(4))
    return meshes


def hits(faces, a, b, axis=1):
    """Intersections of a line parallel to axis at the other two coordinates."""
    other = [i for i in range(3) if i != axis]
    t = faces[:, :, other]
    e = t[:, 1] - t[:, 0]
    f = t[:, 2] - t[:, 0]
    d = np.array([a, b]) - t[:, 0]
    det = e[:, 0]*f[:, 1] - e[:, 1]*f[:, 0]
    ok = np.abs(det) > 1e-12
    u = np.zeros(len(t)); v = np.zeros(len(t))
    u[ok] = (d[ok, 0]*f[ok, 1] - d[ok, 1]*f[ok, 0])/det[ok]
    v[ok] = (e[ok, 0]*d[ok, 1] - e[ok, 1]*d[ok, 0])/det[ok]
    ok &= (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8)
    return (faces[ok, 0, axis] + u[ok]*(faces[ok, 1, axis]-faces[ok, 0, axis]) + v[ok]*(faces[ok, 2, axis]-faces[ok, 0, axis])).tolist()


def validate(meshes):
    errors = []
    def check(condition, message):
        if not condition:
            errors.append(message)
    for name, tri in meshes.items():
        if tri.ndim != 3 or tri.shape[1:] != (3, 3) or not len(tri) or not np.isfinite(tri).all():
            raise ValueError('invalid triangles: ' + name)
    for name in ('BODY_RAMP', 'BODY_PLATFORM'):
        if name not in meshes:
            errors.append('missing ' + name)
    if errors:
        return {'ok': False, 'errors': errors}
    ramp, platform = meshes['BODY_RAMP'], meshes['BODY_PLATFORM']
    profiles = []
    for x in np.linspace(-2.9, 1.9, 13):
        row = []
        for z in (-.7, 0., .7):
            h = hits(ramp, x, z)
            if not h:
                errors.append(f'ramp coverage missing at x={x:.3f}, z={z:.3f}')
            else:
                row.append(max(h))
        profiles.append(row)
    if all(len(row) == 3 for row in profiles):
        check(all(profiles[i+1][j] > profiles[i][j]+.005 for i in range(12) for j in range(3)), 'ramp not continuously ascending +X')
        check(max(abs(h-profiles[i][1]) for i,row in enumerate(profiles) for h in row) < .05, 'ramp cross-slope excessive')
    land = []
    for x in (2.1, 2.5, 2.9):
        for z in (-.7, 0., .7):
            h = hits(platform, x, z)
            if not h:
                errors.append(f'landing coverage missing at {x}, {z}')
            else:
                land.append(max(h))
    if len(land) == 9:
        check(max(land)-min(land) <= .03, 'landing not level')
    for z in (-.7, 0., .7):
        a, b = hits(ramp, 1.99, z), hits(platform, 2.01, z)
        check(bool(a and b) and abs(max(a)-max(b)) <= .04, f'ramp/landing discontinuity z={z}')
    # Require an actual downward line hit at ground, not merely an AABB minimum.
    ground = any(any(abs(h) <= .035 for h in hits(ramp, x, z)) for x in (-3., -2.99, -2.98) for z in (-.7, 0., .7))
    check(ground, 'ramp toe has no sampled ground contact at Y=0')
    for x in (-2.8, -1.5, 0., 1.8, 2.2, 2.8):
        for z in (-.7, 0., .7):
            ground_hits = hits(ramp if x < 2 else platform, x, z)
            check(any(abs(h) <= .035 for h in ground_hits), f'body ground support absent x={x} z={z}')
    posts = {s: sorted(n for n in meshes if re.fullmatch(r'POST_'+s+r'_\d+', n)) for s in ('L', 'R')}
    rails = {s: sorted(n for n in meshes if re.fullmatch(r'RAIL_'+s+r'_\w+', n)) for s in ('L', 'R')}
    for s in ('L', 'R'):
        check(len(posts[s]) >= 2, f'missing posts {s}')
        check(bool(rails[s]), f'missing rails {s}')
        for name in posts[s]:
            p = meshes[name]; lo = p.min(axis=(0,1)); hi = p.max(axis=(0,1))
            # Compare actual bottom and top triangles at every footprint sample.
            # An intersection anywhere in the post span admits deeply buried bases.
            samples = [(x,z) for x in np.linspace(lo[0]+.2*(hi[0]-lo[0]), hi[0]-.2*(hi[0]-lo[0]), 3) for z in np.linspace(lo[2]+.2*(hi[2]-lo[2]), hi[2]-.2*(hi[2]-lo[2]), 3)]
            deck = np.concatenate((ramp, platform))
            for x,z in samples:
                bottom, surface = hits(p,x,z), hits(deck,x,z)
                if not bottom or not surface or abs(min(bottom)-max(surface)) > .005:
                    errors.append(f'{name} lacks triangle deck support at x={x:.3f} z={z:.3f}: base={min(bottom) if bottom else None} deck={max(surface) if surface else None}')
            mounted = any(any(lo[1]-.025 <= h <= hi[1]+.025 for h in hits(meshes[r], x, z)) for r in rails[s] for x,z in samples)
            check(mounted, f'{name} lacks triangle rail mount')
            check((lo[2]+hi[2])/2 < 0 if s == 'L' else (lo[2]+hi[2])/2 > 0, f'{name} on wrong side')
        # Each rail end must meet post or another rail at its actual cross-section;
        # use an inset to avoid sloped end-cap AABB corners and near-contact tolerance.
        for name in rails[s]:
            rail = meshes[name]; lo = rail.min(axis=(0,1)); hi = rail.max(axis=(0,1))
            z = (lo[2]+hi[2])/2
            supporters = [meshes[n] for n in posts[s]+rails[s] if n != name]
            for side, x in [('start', lo[0]+.02), ('end', hi[0]-.02)]:
                rh = hits(rail, x, z)
                supported = False
                for support in supporters:
                    for sx in (x-.025, x, x+.025):
                        sh = hits(support, sx, z)
                        if rh and sh and min(rh) <= max(sh)+.025 and max(rh) >= min(sh)-.025:
                            supported = True
                            break
                    if supported:
                        break
                check(supported, f'{name} {side} lacks triangle endpoint support')
    # Sweep lines along X through the walking corridor, above walking surface.
    obstacles = [v for n,v in meshes.items() if n not in ('BODY_RAMP','BODY_PLATFORM')]
    if obstacles and all(len(row) == 3 for row in profiles) and len(land) == 9:
        solids = np.concatenate(obstacles)
        for z in (-.55, 0., .55):
            for clearance in (.15, .45, .8, 1.2, 1.6):
                # Horizontal lines with a piecewise ramp-height filter.
                for y in np.linspace(.15, max(land)+1.6, 18):
                    for x in hits(solids, y, z, axis=0):
                        if -2.9 <= x <= 2.9:
                            deck = hits(ramp if x < 2 else platform, x, z)
                            if deck and abs(y-max(deck)-clearance) <= .06:
                                errors.append(f'passage obstruction x={x:.3f} y={y:.3f} z={z:.3f}')
    grips = [n for n in meshes if n.startswith('GRIP_')]
    check(bool(grips), 'missing GRIP_ meshes')
    for name in grips:
        for x,y,z in meshes[name].reshape(-1, 3):
            deck = hits(ramp if x < 2 else platform, x, z)
            if not deck or y > max(deck)+.10 or y < max(deck)-.10:
                errors.append(f'{name} is detached from deck or obstructs passage')
                break
    return {'ok': not errors, 'errors': errors, 'posts': {s: len(posts[s]) for s in posts}, 'rails': {s: len(rails[s]) for s in rails}, 'rail_endpoints_checked': sum(map(len, rails.values())) * 2, 'scope': 'nine post-footprint samples at 0.005 m tolerance, two rail-end cross-sections each at 0.025 m tolerance, finite passage lines; not physics, exhaustive clearance, or structural certification'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path', nargs='?', type=Path, default=DEFAULT)
    args = ap.parse_args()
    try:
        report = validate(load_triangles(args.path))
    except Exception as exc:
        report = {'ok': False, 'errors': [f'{type(exc).__name__}: {exc}']}
    print(json.dumps(report, indent=2))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
