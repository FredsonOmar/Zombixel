"""World-triangle bicycle shelter audit. CLI: geometry.py MODEL.glb CONFIG.json.

Config: tolerance, slab (node name), roof (node name), posts (4 node names),
racks (6 node names), roof_axis (0=X or 2=Z, cross-vault direction),
roof_min_rise, roof_min_thickness, rack_axis (0=X or 2=Z, direction between
legs), and optional post_top_support (node name, defaults to roof). Names are
unique mesh *node* names, not material names. World coordinates are Y-up.
All tests are finite triangle samples, not structural/physics certification.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('shelter_ramp_reader', ROOT / 'ferramentas/rural_livestock_loading_ramp/geometry.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
load_triangles, hits = reader.load_triangles, reader.hits


def bounds(t):
    return t.min(axis=(0, 1)), t.max(axis=(0, 1))


def validate(meshes, config):
    errors = []
    measurements = {'posts': [], 'racks': [], 'roof': []}
    def check(ok, message):
        if not ok:
            errors.append(message)
    try:
        tol = float(config['tolerance'])
        rise = float(config['roof_min_rise'])
        thick = float(config['roof_min_thickness'])
        ra, ua = config['roof_axis'], config['rack_axis']
        if not np.isfinite([tol, rise, thick]).all() or min(tol, rise, thick) <= 0 or ra not in (0, 2) or ua not in (0, 2):
            raise ValueError('invalid positive criteria or axes')
        posts, racks = config['posts'], config['racks']
        if len(posts) != 4 or len(racks) != 6:
            raise ValueError('expected exactly four posts and six racks')
        slab, roof = config['slab'], config['roof']
        names = [slab, roof] + posts + racks
        if len(set(names)) != len(names):
            raise ValueError('component names must be unique')
        support = config.get('post_top_support', roof)
        for name in set(names + [support]):
            if name not in meshes:
                raise ValueError('missing mesh ' + str(name))
        # Blockers can live in any node, including unlisted decorative meshes.
        for name in meshes:
            tri = np.asarray(meshes[name], float)
            if tri.ndim != 3 or tri.shape[1:] != (3, 3) or not len(tri) or not np.isfinite(tri).all():
                raise ValueError('invalid triangles ' + str(name))
            if np.any(np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1) < 1e-12):
                raise ValueError('degenerate triangle ' + str(name))
        pad = meshes[slab]
        def line(t, x, z):
            return hits(t, x, z)
        # Every component is sampled on its own footprint, not a filled AABB.
        def base_contact(t, label, x, z):
            a, b = line(t, x, z), line(pad, x, z)
            ok = bool(a and b) and abs(min(a)-max(b)) <= tol
            check(ok, 'lost slab contact ' + label)
            return ok
        for name in posts:
            tri = meshes[name]; lo, hi = bounds(tri); x, z = (lo[0]+hi[0])/2, (lo[2]+hi[2])/2
            bottom = base_contact(tri, name, x, z)
            a, b = line(tri, x, z), line(meshes[support], x, z)
            top = bool(a and b) and min(abs(max(a)-h) for h in b) <= tol
            check(top, 'lost roof support ' + name)
            measurements['posts'].append({'name': name, 'slab_contact': bottom, 'roof_support': top})
        # A roof must have a real upper and lower surface at 15 interior stations.
        t = meshes[roof]; lo, hi = bounds(t); longaxis = 2 if ra == 0 else 0
        rows = []
        for longfrac in (.2, .5, .8):
            row = []
            for crossfrac in (.1, .3, .5, .7, .9):
                p = np.zeros(3); p[ra] = lo[ra]+crossfrac*(hi[ra]-lo[ra]); p[longaxis] = lo[longaxis]+longfrac*(hi[longaxis]-lo[longaxis])
                h = line(t, p[0], p[2]); span = max(h)-min(h) if h else 0
                check(len(h) >= 2 and span >= thick, 'roof thickness/coverage at '+str((longfrac,crossfrac)))
                row.append(max(h) if h else None)
                measurements['roof'].append({'x': p[0], 'z': p[2], 'thickness': span})
            rows.append(row)
            if all(v is not None for v in row):
                check(row[2]-max(row[0], row[4]) >= rise, 'roof curvature/rise')
                check(row[1] > row[0]+tol and row[2] > row[1]+tol and row[2] > row[3]+tol and row[3] > row[4]+tol, 'roof curvature/profile')
        # Each rack's opening is tested at three heights: no surface may cross
        # its center, while both legs have triangle hits and touch the slab.
        other = 2 if ua == 0 else 0
        for name in racks:
            tri = meshes[name]; lo, hi = bounds(tri); width = hi[ua]-lo[ua]; height = hi[1]-lo[1]
            check(width > 4*tol and height > 4*tol, 'rack invalid extent '+name)
            center = (lo+hi)/2; foot_results = []
            for f in (.04, .96):
                p = center.copy(); p[ua] = lo[ua]+f*width
                foot_results.append(base_contact(tri, name+' foot '+str(f), p[0], p[2]))
            open_results = []
            for f in (.2, .4, .6):
                y = lo[1]+f*height
                # Horizontal line through the tube midplane and leg-height.
                h = hits(tri, y, center[other], axis=ua) if ua == 0 else hits(tri, center[other], y, axis=ua)
                left = any(v < lo[ua]+.25*width for v in h)
                right = any(v > lo[ua]+.75*width for v in h)
                empty = not any(lo[ua]+.3*width < v < lo[ua]+.7*width for v in h)
                open_results.append(bool(left and right and empty))
            check(all(open_results), 'rack opening/legs '+name)
            # Probe through the rack plane, not just along its legs. This finds
            # surfaces in other nodes as well as filler merged into this rack.
            # Limit hits to the tube depth so distant structures do not count.
            blockers = []
            for yf in (.2, .4, .6):
                for wf in (.35, .5, .65):
                    p = center.copy(); p[1] = lo[1]+yf*height; p[ua] = lo[ua]+wf*width
                    for node, faces in meshes.items():
                        coords = [p[i] for i in range(3) if i != other]
                        h = hits(faces, *coords, axis=other)
                        if any(lo[other]-tol <= v <= hi[other]+tol for v in h):
                            blockers.append({'node': node, 'height_fraction': yf, 'width_fraction': wf})
            check(not blockers, 'rack opening blocker '+name)
            # At midspan, a vertical line must intersect the top crossbar.
            h = line(tri, center[0], center[2])
            check(bool(h) and max(h) >= lo[1]+.8*height and min(h) >= lo[1]+.65*height, 'rack top/opening '+name)
            measurements['racks'].append({'name': name, 'feet': foot_results, 'opening': open_results, 'blockers': blockers})
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        errors.append('invalid configuration or geometry: '+str(exc))
    return {'ok': not errors, 'errors': errors, 'measurements': measurements,
            'scope': 'world-space triangle line samples: 15 roof profiles, four post contacts, six rack feet/openings and nine through-plane blocker samples per rack across all mesh nodes; not exhaustive silhouette, structural or collision certification'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('model', type=Path); ap.add_argument('config', type=Path)
    args = ap.parse_args()
    try:
        report = validate(load_triangles(args.model), json.loads(args.config.read_text(encoding='utf-8')))
        report['model_sha256'] = hashlib.sha256(args.model.read_bytes()).hexdigest()
        report['config_sha256'] = hashlib.sha256(args.config.read_bytes()).hexdigest()
    except Exception as exc:
        report = {'ok': False, 'errors': [f'{type(exc).__name__}: {exc}']}
    print(json.dumps(report, indent=2)); return 0 if report['ok'] else 1

if __name__ == '__main__':
    sys.exit(main())
