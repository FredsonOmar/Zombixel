"""Offline audit of transformed railway-crossing geometry in an exported GLB.

Boxes must pass a closed outward full-coverage proof; lenses may instead be
closed outward convex solids. Finite ray samples are not safety certification.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

_VALIDATOR = Path(__file__).resolve().parent.parent / 'hospital_corridors' / 'validate.py'
_spec_audit = importlib.util.spec_from_file_location('_crossing_gltf_audit', _VALIDATOR)
_gltf = importlib.util.module_from_spec(_spec_audit)
_spec_audit.loader.exec_module(_gltf)

import numpy as np

_READER = Path(__file__).resolve().parent.parent / 'road_noise_barrier' / 'test_assets.py'
_spec = importlib.util.spec_from_file_location('_crossing_box_reader', _READER)
_box = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_box)
EPS = 2e-6
TOL = .001


def convex_proof(part):
    """Closed outward convex triangle shell, welded at export attribute seams."""
    v, f = part['v'], part['f']
    points, ids = np.unique(np.round(v, 6), axis=0, return_inverse=True)
    edges = Counter(); volume = 0.
    for face in f:
        a, b, c = map(int, ids[face]); tri = v[face]
        if len({a, b, c}) != 3:
            return False, 'degenerate face', None
        normal = np.cross(tri[1]-tri[0], tri[2]-tri[0])
        length = np.linalg.norm(normal)
        if length < 1e-12 or np.max((points-tri[0]) @ normal / length) > EPS:
            return False, 'nonconvex, degenerate, or inward face', None
        volume += np.dot(tri[0], np.cross(tri[1], tri[2])) / 6
        for x, y in ((a,b),(b,c),(c,a)):
            edges[(x,y)] += 1
    if volume <= 1e-10 or any(count != 1 or edges[(b,a)] != 1 for (a,b),count in list(edges.items())):
        return False, 'open/nonmanifold/inconsistent winding or nonpositive volume', None
    return True, '', (v.min(axis=0), v.max(axis=0))


def cylinder_proof(part):
    ok, reason, bounds = convex_proof(part)
    if not ok:
        return ok, reason, bounds
    points = np.unique(np.round(part['v'], 6), axis=0)
    if len(points) != 32 or len(part['f']) != 60:
        return False, 'expected two 16-vertex rings and 60 triangles', None
    z = np.unique(points[:, 2])
    if len(z) != 2:
        return False, 'cylinder axis must be Z', None
    rings = [points[np.abs(points[:, 2] - value) < EPS, :2] for value in z]
    if any(len(r) != 16 for r in rings):
        return False, 'incorrect ring vertex count', None
    center = rings[0].mean(axis=0)
    radius = np.linalg.norm(rings[0] - center, axis=1)
    angles = np.sort(np.mod(np.arctan2(rings[0][:, 1]-center[1], rings[0][:, 0]-center[0]), 2*np.pi))
    spacing = np.diff(np.r_[angles, angles[0]+2*np.pi])
    if radius.min() < EPS or np.ptp(radius) > EPS*2 or np.max(abs(spacing-2*np.pi/16)) > .0001:
        return False, 'ring is not a regular circular 16-gon', None
    if not np.allclose(rings[0], rings[1], atol=EPS, rtol=0):
        return False, 'rings do not align', None
    return True, '', bounds


def audit(path):
    path = Path(path).resolve()
    raw, doc, parts = _box.load_glb(path)
    errors = []
    checks = 0
    measurements = {}

    def check(condition, message):
        nonlocal checks
        checks += 1
        if not condition:
            errors.append(message)

    exact = {'ballast'} | {f'rail_{s}_{layer}' for s in 'LR' for layer in ('foot', 'web', 'head')}
    exact |= {f'gate_{s}_{part}' for s in 'AB' for part in ('base', 'post', 'head')}
    exact |= {f'signal_{s}_support' for s in 'AB'}
    patterns = {'sleepers': r'sleeper_(\d+)', 'deck': r'deck_(\d+)',
                **{f'arm_{s}': rf'arm_{s}_segment_(\d+)' for s in 'AB'},
                **{f'lens_{s}': rf'signal_{s}_lens_(\d+)' for s in 'AB'}}
    groups = {group: sorted(n for n in parts if re.fullmatch(pattern, n))
              for group, pattern in patterns.items()}
    known = exact | {n for names in groups.values() for n in names}
    missing = sorted(exact - parts.keys())
    extra = sorted(parts.keys() - known)
    check(not missing and not extra, f'component inventory mismatch: missing={missing}, extra={extra}')
    for group, names in groups.items():
        check(bool(names), f'missing component group: {group}')
        indices = [int(re.search(r'(\d+)$', name).group(1)) for name in names]
        check(len(indices) == len(set(indices)), f'{group}: duplicate numerical indices')
    measurements['inventory'] = {'component_count': len(parts), 'missing': missing,
                                 'unexpected': extra, 'groups': groups}

    bad = {}
    for name, part in parts.items():
        is_lens = bool(re.fullmatch(r'signal_[AB]_lens_\d+', name))
        ok, reason, bounds = cylinder_proof(part) if is_lens else _box.box_proof(part)
        if ok and is_lens:
            part['convex_lens'] = True
        if ok:
            inverted = dict(part, f=part['f'][:, ::-1])
            missing_face = dict(part, f=part['f'][:-1])
            proof = cylinder_proof if is_lens else _box.box_proof
            check(not proof(inverted)[0], f'{name}: inverted winding control missed')
            check(not proof(missing_face)[0], f'{name}: missing face control missed')
            if not is_lens:
                duplicate = dict(part, f=np.concatenate([part['f'], part['f']]))
                check(not proof(duplicate)[0], f'{name}: duplicate shell control missed')
        check(ok, f'{name}: closed geometry proof failed: {reason}')
        if ok:
            part['box'] = bounds
        else:
            bad[name] = reason
    measurements['geometry'] = {'triangle_count': sum(len(p['f']) for p in parts.values()),
                                'boxes_proved': sum('box' in p and not p.get('convex_lens') for p in parts.values()),
                                'convex_lenses_proved': sum(bool(p.get('convex_lens')) for p in parts.values()), 'unproved': bad}
    if parts and not bad:
        lo = np.min([p['box'][0] for p in parts.values()], axis=0)
        hi = np.max([p['box'][1] for p in parts.values()], axis=0)
        measurements['geometry']['bounds_min'] = lo.tolist()
        measurements['geometry']['bounds_max'] = hi.tolist()
        measurements['geometry']['dimensions'] = (hi - lo).tolist()

    materials = doc.get('materials', [])
    for name, part in parts.items():
        check(all(isinstance(m, int) and 0 <= m < len(materials) for m in part['materials']),
              f'{name}: missing or invalid material reference')
    for i, material in enumerate(materials):
        pbr = material.get('pbrMetallicRoughness', {})
        rgba = pbr.get('baseColorFactor', [1, 1, 1, 1])
        check(len(rgba) == 4 and all(isinstance(x, (int, float)) and np.isfinite(x) and 0 <= x <= 1 for x in rgba),
              f'material {i}: invalid base color factor')
    measurements['resources'] = {'materials': len(materials), 'images': len(doc.get('images', [])),
                                 'textures': len(doc.get('textures', []))}
    check(not doc.get('animations'), 'asset is expected to be static; animations present')
    check(not doc.get('skins'), 'asset is expected to be static; skins present')

    def available(name):
        return name in parts and 'box' in parts[name]

    def separation(a, b):
        alo, ahi = parts[a]['box']; blo, bhi = parts[b]['box']
        return np.maximum(np.maximum(alo - bhi, blo - ahi), 0.)

    # Pairwise volume intersection for proved axis-aligned boxes. Lens AABBs
    # are conservative: separation or contact within 0.5 mm is accepted.
    names = sorted(n for n in parts if available(n))
    def interiors_overlap(a, b, tolerance):
        alo,ahi=a['box']; blo,bhi=b['box']
        return bool(np.all(np.minimum(ahi,bhi)-np.maximum(alo,blo) > tolerance))
    for i, a in enumerate(names):
        for b in names[i+1:]:
            alo,ahi=parts[a]['box']; blo,bhi=parts[b]['box']
            overlap=np.minimum(ahi,bhi)-np.maximum(alo,blo)
            tolerance = .0005 if parts[a].get('convex_lens') or parts[b].get('convex_lens') else EPS
            check(not interiors_overlap(parts[a],parts[b],tolerance), f'interior overlap {a}/{b}: {overlap.tolist()}')
    for a in names:
        if not parts[a].get('convex_lens'):
            check(interiors_overlap(parts[a],dict(parts[a]),EPS), f'{a}: duplicate box pair control missed')
    measurements['pairwise_overlap'] = {'method':'proved box AABB intersection; conservative lens AABB, 0.5mm tolerance for lens pairs'}

    relations = []
    def near(a, b):
        if not available(a) or not available(b):
            check(False, f'{a} / {b}: relation unavailable')
            return
        delta = separation(a, b)
        ok = bool(np.max(delta) <= TOL + EPS)
        check(ok, f'{a} / {b}: separated by {delta.tolist()} (tolerance {TOL})')
        relations.append({'a': a, 'b': b, 'separation': delta.tolist(), 'passed': ok})

    for name in groups['sleepers']:
        near(name, 'ballast')
    for side in 'LR':
        near(f'rail_{side}_foot', f'rail_{side}_web')
        near(f'rail_{side}_web', f'rail_{side}_head')
        foot = f'rail_{side}_foot'
        if available(foot):
            candidates = [n for n in groups['sleepers'] if available(n) and np.max(separation(foot, n)) <= TOL + EPS]
            check(bool(candidates), f'{foot}: no sleeper within tolerance')
        else:
            check(False, f'{foot}: sleeper relation unavailable')
    measurements['proximity'] = {'relations': relations, 'tolerance': TOL,
                                  'method': 'minimum axis separations between proved closed boxes; not full seating or attachment'}

    # Rail heads define the track direction; look for deck occupation in each
    # head's transverse strip over its longitudinal extent and vertical range.
    # This proves separation only within that strip, not a certified gauge.
    heads = [f'rail_{s}_head' for s in 'LR']
    gaps = []
    if all(available(n) for n in heads):
        sizes = [parts[n]['box'][1] - parts[n]['box'][0] for n in heads]
        axes = [int(np.argmax(s[[0, 2]])) for s in sizes]
        check(axes[0] == axes[1], 'rail heads have different horizontal major axes')
        longitudinal = (0, 2)[axes[0]]
        transverse = 2 if longitudinal == 0 else 0
        for head in heads:
            hlo, hhi = parts[head]['box']
            for deck in groups['deck']:
                if not available(deck):
                    check(False, f'{deck}: flangeway test unavailable')
                    continue
                dlo, dhi = parts[deck]['box']
                if min(hhi[longitudinal], dhi[longitudinal]) - max(hlo[longitudinal], dlo[longitudinal]) <= EPS:
                    continue
                # Only geometry reaching the head's vertical span can obstruct it.
                if min(hhi[1], dhi[1]) - max(hlo[1], dlo[1]) <= EPS:
                    continue
                gap = max(dlo[transverse] - hhi[transverse], hlo[transverse] - dhi[transverse])
                gaps.append({'rail': head, 'deck': deck, 'signed_transverse_gap': float(gap)})
                check(gap > EPS, f'{head} / {deck}: deck intrudes into rail-head strip (gap={gap})')
        measurements['flangeway'] = {'longitudinal_axis': longitudinal, 'transverse_axis': transverse,
                                     'head_deck_pairs_at_common_height_and_length': gaps,
                                     'method': 'proved-box projection only; no wheel profile, minimum gap or continuous-path guarantee'}
    else:
        check(False, 'flangeway test unavailable: rail head missing or not a proved box')
    measurements['limitations'] = [
        'Only named box components in the active GLB scene are supported; box proof requires 12 outward triangles and box-corner vertices.',
        'Proximity does not prove full support, fasteners, physical stability, collision, or operation.',
        'Flangeway test checks only deck intrusion into rail-head strips where heights and lengths overlap; no certified rail gauge or wheel clearance.',
        'No Godot import, rendering, material appearance, performance, animation operation, or engineering/safety certification.',
        'Not a complete glTF validator; images and texture contents, normals, UVs and unused scene nodes are not audited.'
    ]
    # Independent GLB accessor/primitive validator, including finite UVs and unit normals.
    validator = _gltf.Audit(path)
    report = validator.run()
    check(not report['errors'], 'GLB audit: ' + '; '.join(report['errors']))
    check(report['metrics']['degenerate_triangles'] == 0, 'degenerate exported triangles')
    for mi, mesh in enumerate(doc.get('meshes', [])):
        for pi, primitive in enumerate(mesh.get('primitives', [])):
            attrs = primitive.get('attributes', {})
            check('NORMAL' in attrs and 'TEXCOORD_0' in attrs,
                  f'mesh {mi} primitive {pi}: normal or UV missing')
            if 'NORMAL' in attrs and 'POSITION' in attrs:
                na=doc['accessors'][attrs['NORMAL']]; pa=doc['accessors'][attrs['POSITION']]
                n=np.asarray(validator.accessor(attrs['NORMAL']),float)
                v=np.asarray(validator.accessor(attrs['POSITION']),float)
                valid=(na.get('type')=='VEC3' and na.get('componentType')==5126 and na['count']==pa['count'] and n.shape==v.shape and n.ndim==2 and n.shape[1]==3 and np.isfinite(n).all() and np.all(abs(np.linalg.norm(n,axis=1)-1)<.001))
                check(valid, f'mesh {mi} primitive {pi}: normals must be finite unit VEC3 per vertex')
                if valid:
                    idx=np.asarray(validator.accessor(primitive['indices']),int).reshape(-1) if 'indices' in primitive else np.arange(len(v))
                    faces=idx.reshape(-1,3); tri=v[faces]; cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); lengths=np.linalg.norm(cross,axis=1)
                    dots=np.einsum('ij,ikj->ik',cross,n[faces])
                    check(bool(np.all(lengths>1e-12) and np.all(dots>lengths[:,None]*1e-5)), f'mesh {mi} primitive {pi}: normals inconsistent with outward winding')
    measurements['gltf_audit'] = report

    for group, count in [('sleepers',8), ('deck',3), ('arm_A',8), ('arm_B',8), ('lens_A',2), ('lens_B',2)]:
        check(len(groups[group]) == count, f'{group}: expected {count}, got {len(groups[group])}')
    relations = []
    def add(a,b,axis,sign): relations.append((a,b,axis,sign))
    for sleeper in groups['sleepers']:
        add(sleeper,'ballast',1,-1)
        for side in 'LR': add(f'rail_{side}_foot',sleeper,1,-1)
    for deck in groups['deck']: add(deck,'ballast',1,-1)
    for side in 'LR':
        add(f'rail_{side}_web',f'rail_{side}_foot',1,-1)
        add(f'rail_{side}_head',f'rail_{side}_web',1,-1)
    for side in 'AB':
        add(f'gate_{side}_base','ballast',1,-1)
        add(f'gate_{side}_post',f'gate_{side}_base',1,-1)
        add(f'gate_{side}_head',f'gate_{side}_post',1,-1)
        arms = sorted(groups['arm_'+side], key=lambda n:int(n.rsplit('_',1)[1]))
        for i, arm in enumerate(arms): add(arm, f'gate_{side}_head' if i == 0 else arms[i-1],1,-1)
        sign = -1 if side == 'A' else 1
        add(f'signal_{side}_support',f'gate_{side}_head',2,sign)
        for lens in groups['lens_'+side]: add(lens,f'signal_{side}_support',2,sign)

    def contact(scene,a,b,axis,sign,shift=0.):
        if a not in scene or b not in scene or not available(a) or not available(b): return False, None
        src, dst = scene[a], scene[b]
        if shift:
            vector=np.zeros(3); vector[axis]=shift
            src=dict(src, v=src['v']+vector, box=(src['box'][0]+vector,src['box'][1]+vector))
        lo,hi = src['box']; blo,bhi = dst['box']
        uv = [i for i in range(3) if i != axis]
        lower = np.maximum(lo[uv],blo[uv]); upper = np.minimum(hi[uv],bhi[uv])
        if np.any(upper-lower <= EPS): return False, None
        s = hi[axis] if sign > 0 else lo[axis]
        t = blo[axis] if sign > 0 else bhi[axis]
        gap = (t-s)*sign
        if abs(gap) > TOL+EPS: return False, float(gap)
        origin = np.zeros(3); origin[uv] = (lower+upper)/2; origin[axis] = s
        direction = np.zeros(3); direction[axis] = -sign
        source_hit = any((q is not None and abs(q) < EPS*2) for q in
                         (_box.ray_triangle(origin,direction,src['v'][f]) for f in src['f']))
        origin[axis] = t; direction[axis] = sign
        target_hit = any((q is not None and abs(q) < EPS*2) for q in
                         (_box.ray_triangle(origin,direction,dst['v'][f]) for f in dst['f']))
        return bool(source_hit and target_hit), float(gap)
    rel_results = []
    for a,b,axis,sign in relations:
        ok, gap = contact(parts,a,b,axis,sign)
        full = (b == 'ballast' or (a.endswith('_post') and b.endswith('_base')) or
                ('_lens_' in a and b.endswith('_support')) or
                ('_segment_0' in a and b.endswith('_head')))
        if full and available(a) and available(b):
            uv=[i for i in range(3) if i != axis]
            lo,hi=parts[a]['box']; blo,bhi=parts[b]['box']
            contained=bool(np.all(lo[uv]>=blo[uv]-EPS) and np.all(hi[uv]<=bhi[uv]+EPS))
            check(contained, f'full footprint unsupported: {a} / {b}')
        check(ok, f'contact {a} -> {b} failed, signed gap={gap}')
        removed = dict(parts); removed.pop(b,None)
        check(not contact(removed,a,b,axis,sign)[0], f'{a}/{b}: removed-target control failed')
        check(not contact(parts,a,b,axis,sign,-sign*.002)[0], f'{a}/{b}: lift control failed')
        check(not contact(parts,a,b,axis,sign,sign*.002)[0], f'{a}/{b}: burial control failed')
        rel_results.append({'source':a,'target':b,'axis':axis,'sign':sign,'gap':gap,'passed':ok})
    check(available('ballast') and abs(float(parts['ballast']['box'][0][1])) <= TOL,
          'ballast ground datum must be y=0')
    measurements['contact_graph'] = {'relations':rel_results,'tolerance':TOL,
        'controls':'each target removed, source lifted 0.002 and buried 0.002; triangle face-center probes; signed plane distance'}

    stripe_colors = {}
    for side in 'AB':
        arms = sorted(groups['arm_'+side], key=lambda n:int(n.rsplit('_',1)[1]))
        colors = []
        for arm in arms:
            factors=[]
            for index in parts[arm]['materials']:
                if isinstance(index,int) and 0 <= index < len(materials):
                    pbr=materials[index].get('pbrMetallicRoughness',{})
                    check('baseColorTexture' not in pbr, f'{arm}: textured stripe not supported')
                    factors.append(pbr.get('baseColorFactor',[1,1,1,1]))
            check(bool(factors) and all(np.allclose(factors[0],c) for c in factors), f'{arm}: inconsistent colors')
            colors.append(factors[0] if factors else [0,0,0,0])
        for i,c in enumerate(colors):
            red = c[0] > .4 and c[0] > 2*c[1] and c[0] > 2*c[2]
            white = min(c[:3]) > .6 and max(c[:3])-min(c[:3]) < .15
            check(red if i%2==0 else white, f'{arms[i]}: wrong effective stripe color {c}')
        stripe_colors[side]=colors
    measurements['stripe_colors'] = stripe_colors

    def hits(origin, direction, names=None, end=None, obstruction=None):
        result=[]
        if obstruction is not None:
            t = _box.ray_triangle(np.array(origin,float),np.array(direction,float),obstruction)
            if t is not None and t >= 0 and (end is None or t <= end): result.append((float(t),'__control_obstruction__'))
        for name,p in parts.items():
            if names is not None and name not in names: continue
            for f in p['f']:
                t=_box.ray_triangle(np.array(origin,float),np.array(direction,float),p['v'][f])
                if t is not None and t >= 0 and (end is None or t <= end): result.append((float(t),name))
        return sorted(result)
    gap_results=[]
    feet=sorted([f'rail_{s}_foot' for s in 'LR'], key=lambda n:parts[n]['box'][0][0] if available(n) else 0)
    decks=sorted(groups['deck'], key=lambda n:parts[n]['box'][0][0] if available(n) else 0)
    if all(available(n) for n in feet+decks+['ballast']) and len(decks)==3:
        pairs=[(decks[0],feet[0]),(feet[0],decks[1]),(decks[1],feet[1]),(feet[1],decks[2])]
        for left,right in pairs:
            low=parts[left]['box'][1][0]; high=parts[right]['box'][0][0]
            check(high-low > 2*EPS, f'closed flangeway {left}/{right}')
            x=(low+high)/2
            for z in np.linspace(-1.4,1.4,9):
                ray=hits([x,.49,z],[0,-1,0],end=.29+EPS)
                check(bool(ray and ray[0][1]=='ballast' and abs(ray[0][0]-.29)<EPS*2), f'flangeway {left}/{right} z={z}: first hit not ballast: {ray[:1]}')
                y=.34
                lh=hits([x,y,z],[-1,0,0],{left,right}); rh=hits([x,y,z],[1,0,0],{left,right})
                check(bool(lh and rh and lh[0][1]==left and rh[0][1]==right), f'flangeway adjacent faces missing: {left}/{right} z={z}')
                tri=np.array([[x-.001,.3,z-.01],[x+.001,.3,z-.01],[x,.3,z+.01]])
                negative=hits([x,.49,z],[0,-1,0],end=.29+EPS,obstruction=tri)
                check(bool(negative and negative[0][1]=='__control_obstruction__'), 'flangeway obstruction control missed')
            gap_results.append({'left':left,'right':right,'width':float(high-low),'samples':9})
    else: check(False,'flangeway ray audit unavailable')
    measurements['flangeway_rays']={'gaps':gap_results,'method':'36 downward full-assembly rays, y=.49.. .20, z=-1.4..1.4; adjacent faces and synthetic obstruction controls'}
    road=[]
    for y in np.linspace(.6,3.5,10):
        for z in (-1.,0.,1.):
            found=hits([-3.6,y,z],[1,0,0],end=7.2)
            check(not found, f'road corridor obstructed y={y} z={z}: {found[:1]}')
            tri=np.array([[0,y-.01,z-.01],[0,y+.01,z-.01],[0,y,z+.01]])
            negative=hits([-3.6,y,z],[1,0,0],end=7.2,obstruction=tri)
            check(any(n=='__control_obstruction__' for _,n in negative), 'road obstruction control missed')
            road.append({'y':float(y),'z':z,'hits':len(found)})
    measurements['road_rays']={'samples':road,'scope':'x -3.6..3.6; y .6..3.5; z -1,0,1; finite samples'}
    measurements['limitations'] = ['Finite rays and triangle-center contact probes do not certify structural, vehicle or railway safety.',
        'No engine import, renderer, visual acceptance or operation tested.',
        'Convex lens contact uses real support-axis face probes; boxes require full closed outward box proof.']
    surface_spec=importlib.util.spec_from_file_location('_crossing_full_surfaces',Path(__file__).parent/'test_surfaces.py')
    surfaces=importlib.util.module_from_spec(surface_spec);surface_spec.loader.exec_module(surfaces)
    surface_report=surfaces.run(path)
    checks+=surface_report['tests']
    if not surface_report['passed'] or surface_report['sha256']!=hashlib.sha256(raw).hexdigest():
        errors.append('Surface/datum supplement failed: '+str(surface_report['errors']))
    return {'passed': not errors, 'sha256': hashlib.sha256(raw).hexdigest(), 'tests': checks,
            'measurements': measurements, 'surface_supplement': surface_report, 'errors': errors}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    args = parser.parse_args()
    try:
        result = audit(Path(args.model))
    except Exception as exc:
        path = Path(args.model)
        try:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            digest = None
        result = {'passed': False, 'sha256': digest, 'tests': 0, 'measurements': {},
                  'errors': [f'audit could not complete: {type(exc).__name__}: {exc}']}
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
