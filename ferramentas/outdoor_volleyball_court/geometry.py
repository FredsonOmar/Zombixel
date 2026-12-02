"""Offline transformed-triangle court audit; no Blender or Godot required.

CLI: python -B geometry.py MODEL.glb CONFIG.json --report REPORT.json
API: validate(meshes, config), where meshes maps node names to world triangles.
Coordinates are glTF X,Y(up),Z. Config schema is documented in validate().
The caller must explicitly enumerate every component and intended interface.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('court_glb_reader', ROOT / 'ferramentas/rural_livestock_loading_ramp/geometry.py')
_reader = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_reader)
load_triangles = _reader.load_triangles
line_hits = _reader.hits


def box_info(tri, tol):
    """Prove a closed, oriented, axis-aligned rectangular box from triangles."""
    t = np.asarray(tri, dtype=float)
    if t.ndim != 3 or t.shape[1:] != (3, 3) or not len(t) or not np.isfinite(t).all():
        raise ValueError('invalid triangles')
    lo, hi = t.min(axis=(0, 1)), t.max(axis=(0, 1))
    if np.any(hi-lo <= tol):
        raise ValueError('zero extent')
    edges = {}; volume = 0.0
    for p in t:
        n = np.cross(p[1]-p[0], p[2]-p[0])
        if np.linalg.norm(n) <= tol*tol:
            raise ValueError('degenerate triangle')
        # Each triangle must lie on one of the six box planes.
        if not any(np.all(np.abs(p[:, k]-v) <= tol) for k in range(3) for v in (lo[k], hi[k])):
            raise ValueError('non-box face')
        volume += np.dot(p[0], np.cross(p[1], p[2]))/6
        vs = [tuple(np.rint(x/tol).astype(np.int64)) for x in p]
        for a,b in zip(vs, vs[1:]+vs[:1]):
            key = tuple(sorted((a,b)))
            count, direction = edges.get(key, (0,0))
            edges[key] = (count+1, direction+(1 if a < b else -1))
    if any(c != 2 or d != 0 for c,d in edges.values()):
        raise ValueError('open, duplicate or inconsistently wound shell')
    expected = float(np.prod(hi-lo))
    if volume <= 0 or abs(volume-expected) > max(tol**3, expected*1e-5):
        raise ValueError('signed volume does not match box')
    return lo, hi, float(volume)


def contact(a, b, axis, sign, tol):
    """Full-footprint box-face support using triangle ray hits; signed gap rejects burial.

    A's face facing B is its minimum if sign=1, maximum if sign=-1.
    A's whole interface must fit B's planar face. Both are proven boxes first.
    """
    al, ah, _ = box_info(a, tol); bl, bh, _ = box_info(b, tol)
    other = [k for k in range(3) if k != axis]
    if any(al[k] < bl[k]-tol or ah[k] > bh[k]+tol for k in other):
        return False
    for u in (.1,.5,.9):
        for v in (.1,.5,.9):
            p = [al[k]+f*(ah[k]-al[k]) for k,f in zip(other,(u,v))]
            aa = line_hits(a,*p,axis=axis); bb = line_hits(b,*p,axis=axis)
            if not aa or not bb:
                return False
            gap = (min(aa)-max(bb)) if sign == 1 else (min(bb)-max(aa))
            if abs(gap) > tol:
                return False
    return True


def finite_hit(triangles, axis, point, start, end, tol):
    """Test actual triangle hits strictly inside a finite axis-parallel segment."""
    other = [k for k in range(3) if k != axis]
    values = line_hits(triangles, point[other[0]], point[other[1]], axis=axis)
    lo, hi = sorted((start,end))
    return any(lo+tol < x < hi-tol for x in values)


def validate(meshes, config):
    """Return {passed, errors, measurements, limitations}.

    Config: tolerance (>0), slab (name), paint (list), posts (2 names),
    baseplates (2 names, corresponding order), net (list of box node names,
    including horizontal strips and separated vertical segments), attachments
    (list of box node names), supports (list of {upper,lower,axis,sign}),
    openings (list of {axis,point:[x,y,z],start,end}). All node names must
    occur in exactly one role, and equal the active-scene mesh inventory.
    Each paint and plate must be supported by slab; each post by its plate;
    all net and attachment pieces must participate in a connected support graph
    rooted at posts. Every support pair uses face contact and full containment
    of upper's footprint (choose upper/lower and sign to suit the interface).
    Each supplied opening is a finite segment through the full assembly; give
    representative cell centers as well as independently chosen strand hit
    segments in strand_probes (same schema). These are sampling, not a proof
    of every hole. Ground datum is slab minimum Y = 0.
    """
    errors=[]; measures={'boxes':{}, 'supports':[], 'openings':[], 'strand_probes':[], 'positive_overlaps':[], 'opposed_face_contacts':[]}
    def check(ok, msg):
        if not ok: errors.append(msg)
    try:
        tol=float(config['tolerance'])
        if not np.isfinite(tol) or tol <= 0 or tol > .01: raise ValueError('tolerance must be finite, >0 and <=0.01')
        slab=config['slab']; paint=config['paint']; posts=config['posts']; plates=config['baseplates']; net=config['net']; attachments=config['attachments']
        roles=[slab]+paint+posts+plates+net+attachments
        if len(posts)!=2 or len(plates)!=2 or not paint or len(net)<2 or not attachments: raise ValueError('incomplete role inventory')
        if len(roles)!=len(set(roles)) or set(roles)!=set(meshes): raise ValueError('role inventory must match all unique mesh nodes')
        info={}
        for name in roles:
            try:
                lo,hi,vol=box_info(meshes[name],tol); info[name]=(lo,hi)
                measures['boxes'][name]={'min':lo.tolist(),'max':hi.tolist(),'signed_volume':vol}
            except (ValueError,TypeError) as exc:
                errors.append(name+': '+str(exc))
        if len(info)!=len(roles): return {'passed':False,'errors':errors,'measurements':measures,'limitations':'Invalid box geometry prevents further checks.'}
        check(abs(info[slab][0][1]) <= tol,'slab ground datum not Y=0')
        # Once each piece has been proved a box, overlap of their open volumes
        # and coplanar contact areas are exactly decidable from extrema.
        for i,a in enumerate(roles):
            for b in roles[i+1:]:
                overlap=np.minimum(info[a][1],info[b][1])-np.maximum(info[a][0],info[b][0])
                eps = min(tol, 1e-6)  # FLOAT export jitter, not support tolerance
                if np.all(overlap > eps): measures['positive_overlaps'].append([a,b])
                elif sum(abs(float(x)) <= eps for x in overlap) == 1 and sum(float(x) > eps for x in overlap) == 2:
                    # Proven closed outward boxes have opposed normals here, not duplicate faces.
                    measures['opposed_face_contacts'].append([a,b])
        check(not measures['positive_overlaps'],'positive-volume intersections')
        supports=config['supports']; pairs=[]
        for s in supports:
            a,b=s['upper'],s['lower']; axis=int(s['axis']); sign=int(s['sign'])
            if a not in info or b not in info or a==b or axis not in (0,1,2) or sign not in (-1,1): raise ValueError('invalid support')
            pair=frozenset((a,b))
            if pair in pairs: raise ValueError('duplicate support pair')
            pairs.append(pair)
            ok=contact(meshes[a],meshes[b],axis,sign,tol)
            measures['supports'].append({'upper':a,'lower':b,'axis':axis,'sign':sign,'passed':ok})
            check(ok,'missing or penetrating interface: '+a+' / '+b)
        required=[(n,slab) for n in paint+plates]+list(zip(posts,plates))
        for a,b in required:
            check(frozenset((a,b)) in pairs,'missing required interface: '+a+' / '+b)
        connected=set(posts)
        for _ in roles:
            for pair in pairs:
                if pair & connected: connected.update(pair)
        for n in net+attachments: check(n in connected,'net/attachment disconnected: '+n)
        alltri=np.concatenate([np.asarray(meshes[n]) for n in roles])
        for key, expected in [('openings',False),('strand_probes',True)]:
            probes=config[key]
            if not probes: raise ValueError(key+' must not be empty')
            for p in probes:
                axis=int(p['axis']); point=np.asarray(p['point'],dtype=float); start=float(p['start']); end=float(p['end'])
                if axis not in (0,1,2) or point.shape!=(3,) or not np.isfinite([*point,start,end]).all() or abs(end-start)<=2*tol: raise ValueError('invalid finite ray')
                hit=finite_hit(alltri,axis,point,start,end,tol)
                measures[key].append({'probe':p,'hit':hit})
                check(hit==expected, key+' unexpected hit result')
    except (KeyError,ValueError,TypeError,IndexError) as exc:
        errors.append('configuration or geometry: '+str(exc))
    return {'passed':not errors,'errors':errors,'measurements':measures,'limitations':'Axis-aligned closed boxes only; finite opening/strand samples; no aesthetics, physics, structure, engine or sport certification.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path); parser.add_argument('config',type=Path); parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    result={'passed':False}
    try:
        result=validate(load_triangles(args.model),json.loads(args.config.read_text(encoding='utf-8')))
        result['sha256']=hashlib.sha256(args.model.read_bytes()).hexdigest()
        result['config_sha256']=hashlib.sha256(args.config.read_bytes()).hexdigest()
    except Exception as exc:
        result={'passed':False,'errors':[repr(exc)]}
    args.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return 0 if result['passed'] else 1

if __name__=='__main__': sys.exit(main())
