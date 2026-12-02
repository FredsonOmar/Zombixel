"""Independent finite-sample world-triangle pipe-rack audit.

CLI: python -B ferramentas/industrial_pipe_rack/geometry.py MODEL.glb CONFIG.json
CONFIG is explicit; see validate() docstring. No authoring dimensions or node names
are guessed. World coordinates are glTF X longitudinal, Y up, Z transverse.
This is not a structural, physics, or exhaustive surface/silhouette certification.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('ramp_triangle_reader', ROOT / 'ferramentas/rural_livestock_loading_ramp/geometry.py')
_ramp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ramp)
load_triangles = _ramp.load_triangles
hits = _ramp.hits


def bounds(t):
    return t.min(axis=(0, 1)), t.max(axis=(0, 1))


def contact(a, b, tolerance, samples=3):
    """Sample vertical line surface contacts over shared XZ footprint.

    On each line compare the uppermost B surface below/near A's bottom; no
    filled AABB is treated as a supporting surface. Penetration beyond tolerance
    fails. At least one sampled triangle contact is required.
    """
    alo, ahi = bounds(a); blo, bhi = bounds(b)
    lo = np.maximum(alo[[0, 2]], blo[[0, 2]])
    hi = np.minimum(ahi[[0, 2]], bhi[[0, 2]])
    if np.any(hi <= lo):
        return {'hits': 0, 'tested': 0, 'min_gap': None}
    gaps = []
    for x in np.linspace(lo[0], hi[0], samples + 2)[1:-1]:
        for z in np.linspace(lo[1], hi[1], samples + 2)[1:-1]:
            ah, bh = hits(a, x, z), hits(b, x, z)
            if ah and bh:
                bottom = min(ah)
                eligible = [h for h in bh if h <= bottom + tolerance]
                if eligible:
                    gaps.append(bottom - max(eligible))
    valid = [gap for gap in gaps if abs(gap) <= tolerance]
    return {'hits': len(valid), 'tested': samples * samples,
            'min_gap': min(gaps, key=abs) if gaps else None}


def point_triangle_distance(point, triangles):
    """Exact minimum point/triangle distance, including edges, for finite points."""
    p=np.asarray(point,float); a,b,c=np.asarray(triangles).transpose(1,0,2)
    dot=lambda x,y: np.einsum('ij,ij->i',x,y)
    ab=b-a; ac=c-a; n=np.cross(ab,ac); nn=dot(n,n)
    q=p-n*(dot(p-a,n)/np.where(nn>1e-24,nn,1))[:,None]
    v=q-a; d00=dot(ab,ab); d01=dot(ab,ac); d11=dot(ac,ac); den=d00*d11-d01*d01
    den=np.where(abs(den)>1e-24,den,1); d20=dot(v,ab); d21=dot(v,ac)
    u=(d11*d20-d01*d21)/den; w=(d00*d21-d01*d20)/den
    best=np.min(np.where((nn>1e-24)&(u>=0)&(w>=0)&(u+w<=1),np.linalg.norm(p-q,axis=1),np.inf))
    for v,w in ((a,b),(b,c),(c,a)):
        d=w-v; dd=dot(d,d); t=np.clip(dot(p-v,d)/np.where(dd>0,dd,1),0,1)
        best=min(best,float(np.min(np.linalg.norm(p-(v+t[:,None]*d),axis=1))))
    return float(best)


def surface_contact(a, b, tolerance):
    """Triangle-edge intersections plus finite vertex-to-triangle proximity.

    Intersection catches embedded liner/seat surfaces even when no sampled
    vertex is near the other surface. Proximity is not exact edge-edge distance.
    """
    def intersects(edges, triangles):
        v0, v1, v2 = triangles.transpose(1, 0, 2)
        e1, e2 = v1-v0, v2-v0
        for tri in edges:
            for p, q in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])):
                d=q-p; h=np.cross(d,e2); det=np.einsum('ij,ij->i',e1,h)
                good=np.abs(det)>1e-12; inv=np.zeros_like(det); inv[good]=1/det[good]
                s=p-v0; u=inv*np.einsum('ij,ij->i',s,h); cross=np.cross(s,e1)
                v=inv*np.einsum('j,ij->i',d,cross); t=inv*np.einsum('ij,ij->i',e2,cross)
                if np.any(good & (u>=-1e-9) & (v>=-1e-9) & (u+v<=1+1e-9) & (t>=-1e-9) & (t<=1+1e-9)): return True
        return False
    intersection=intersects(a,b) or intersects(b,a)
    distances=[point_triangle_distance(p,b) for p in np.unique(a.reshape(-1,3),axis=0)]
    distances.extend(point_triangle_distance(p,a) for p in np.unique(b.reshape(-1,3),axis=0))
    distance=min(distances)
    return {'intersects':bool(intersection),'min_vertex_to_surface_distance':distance,
            'contact':bool(intersection or distance<=tolerance)}


def closed_edges(triangles, weld):
    """Count unmatched/nonmanifold welded triangle edges, not orientation."""
    edges = {}
    for tri in triangles:
        v = [tuple(np.rint(p / weld).astype(np.int64)) for p in tri]
        for a,b in ((v[0],v[1]),(v[1],v[2]),(v[2],v[0])):
            edge=tuple(sorted((a,b))); edges[edge]=edges.get(edge,0)+1
    return sum(n != 2 for n in edges.values())


def validate(meshes, config):
    """Audit explicit config, in world units; missing data always fails.

    Schema: {tolerance: positive number, weld: positive number,
      frames: [name x3], feet: [name x6], saddles: [name x9],
      pipes: [{name, radius, center_y, center_z} x3],
      supports: [{upper, lower, kind} ...], liners: [{name, seat, pipe} x9],
      elbows: [{name, pipe, join_points: [[x,y,z],...],
                silhouette_points: [[x,y,z],...]} ...]}.
    supports must enumerate exactly 6 frame/foot and 9 each saddle/frame and
    saddle/pipe pairs; upper/lower are physically vertical order. Pipe/saddle
    must use upper=pipe. Elbow join_points are actual intended shared surface
    locations, at least three noncollinear points; silhouette_points are at
    least three intended surface points spanning the curved outline. Each point
    is checked against exported triangles, not bounding boxes. The supplied
    points and tolerances are authored inspection criteria, not inferred truth.
    """
    errors=[]; measures={'supports': [], 'pipes': [], 'elbows': [], 'liners': []}
    meshes=dict(meshes)
    def fail(msg): errors.append(msg)
    try:
        tol=float(config['tolerance']); weld=float(config['weld'])
        if not np.isfinite([tol,weld]).all() or tol <= 0 or weld <= 0: raise ValueError('tolerance and weld must be finite and positive')
        for name, members in config.get('groups', {}).items():
            if name in meshes or not members or len(set(members)) != len(members): raise ValueError('invalid group '+name)
            meshes[name]=np.concatenate([meshes[n] for n in members])
        frames=config['frames']; feet=config['feet']; saddles=config['saddles']; pipes=config['pipes']; elbows=config['elbows']; supports=config['supports']; liners=config['liners']
        for group, count in ((frames,3),(feet,6),(saddles,9),(pipes,3)):
            if len(group)!=count: raise ValueError(f'expected {count} entries, got {len(group)}')
        pn=[p['name'] for p in pipes]
        if len(liners)!=9 or len({v['name'] for v in liners})!=9 or {v['seat'] for v in liners}!=set(saddles): raise ValueError('invalid liner mapping')
        allnames=frames+feet+saddles+pn+[e['name'] for e in elbows]+[v['name'] for v in liners]
        if len(set(allnames)) != len(allnames): raise ValueError('component names must be unique across roles')
        if not elbows: raise ValueError('at least one elbow required')
        for name in allnames:
            if name not in meshes: raise ValueError('missing mesh '+name)
            t=np.asarray(meshes[name]);
            if t.ndim != 3 or t.shape[1:] != (3,3) or not len(t) or not np.isfinite(t).all(): raise ValueError('invalid triangles '+name)
        radii=[float(p['radius']) for p in pipes]
        if not np.isfinite(radii).all() or min(radii)<=0 or min(abs(a-b) for i,a in enumerate(radii) for b in radii[i+1:]) <= 2*tol: raise ValueError('three explicitly distinct positive radii required')
        expected={'frame_foot': (set(frames),set(feet),6), 'saddle_frame': (set(saddles),set(frames),9), 'pipe_saddle': (set(pn),set(saddles),9)}
        for kind,(uppers,lowers,count) in expected.items():
            selected=[s for s in supports if s['kind']==kind]
            pairs=[(s['upper'],s['lower']) for s in selected]
            if len(pairs)!=count or len(set(pairs))!=count or any(a not in uppers or b not in lowers for a,b in pairs): raise ValueError('invalid support mapping '+kind)
            if {a for a,b in pairs} != uppers or {b for a,b in pairs} != lowers: raise ValueError('incomplete support coverage '+kind)
            if kind == 'frame_foot' and any(sum(b==foot for a,b in pairs)!=1 for foot in feet): raise ValueError('every foot must map once')
            if kind == 'saddle_frame' and any(sum(a==s for a,b in pairs)!=1 for s in saddles): raise ValueError('every saddle must map once to frame')
            if kind == 'pipe_saddle' and any(sum(b==s for a,b in pairs)!=1 for s in saddles): raise ValueError('every saddle must map once to pipe')
        if len(supports)!=24: raise ValueError('unexpected support entries')
        for liner in liners:
            pair=next(s for s in supports if s['kind']=='pipe_saddle' and s['lower']==liner['seat'])
            if liner['pipe']!=pair['upper']: raise ValueError('liner pipe mapping mismatch '+liner['name'])
            record=dict(liner)
            for role in ('seat','pipe'):
                result=surface_contact(meshes[liner['name']],meshes[liner[role]],tol)
                record[role+'_contact']=result
                if not result['contact']: fail('lost liner '+role+' contact '+liner['name'])
            measures['liners'].append(record)
        for s in supports:
            m=contact(meshes[s['upper']],meshes[s['lower']],tol); m.update(s); measures['supports'].append(m)
            if not m['hits']: fail('lost support '+s['kind']+' '+s['upper']+' / '+s['lower'])
        for p in pipes:
            tri=meshes[p['name']]; lo,hi=bounds(tri); r=float(p['radius']); cy=float(p['center_y']); cz=float(p['center_z'])
            if not np.isfinite([cy,cz]).all(): raise ValueError('nonfinite pipe center')
            samples=[]
            for x in np.linspace(lo[0],hi[0],5)[1:-1]:
                yh=hits(tri,x,cz,axis=1); zh=hits(tri,x,cy,axis=2)
                for h,center in ((yh,cy),(zh,cz)):
                    samples.append(bool(h) and abs(min(h)-(center-r))<=tol and abs(max(h)-(center+r))<=tol)
                # Off-axis chord rejects square sections that match axial extents.
                chord=hits(tri,x,cz + .6*r,axis=1)
                samples.append(bool(chord) and abs(min(chord)-(cy-.8*r))<=tol and abs(max(chord)-(cy+.8*r))<=tol)
            measures['pipes'].append({'name':p['name'],'radius':r,'passed_samples':sum(samples),'samples':len(samples)})
            if not all(samples): fail('pipe radius/cross-section '+p['name'])
            if hi[0]-lo[0] <= max(hi[1]-lo[1],hi[2]-lo[2]): fail('pipe not X-longitudinal '+p['name'])
        for e in elbows:
            if e['pipe'] not in pn: raise ValueError('elbow references unknown pipe')
            join=np.asarray(e['join_points'],float); silhouette=np.asarray(e['silhouette_points'],float)
            for pts in (join,silhouette):
                if pts.ndim!=2 or pts.shape[1]!=3 or len(pts)<3 or not np.isfinite(pts).all() or np.linalg.matrix_rank(pts[1:]-pts[0],tol=1e-8)<2: raise ValueError('elbow points must include three noncollinear finite points')
            tri=meshes[e['name']]; pipe=meshes[e['pipe']]
            jd=[max(point_triangle_distance(q,tri),point_triangle_distance(q,pipe)) for q in join]
            sd=[point_triangle_distance(q,tri) for q in silhouette]
            arc=e['arc']; center=np.asarray(arc['center'],float); R=float(arc['bend_radius']); r=float(arc['tube_radius']); sign=int(arc['x_sign'])
            if center.shape!=(3,) or not np.isfinite(center).all() or not np.isfinite([R,r]).all() or R<=r or r<=0 or sign not in (-1,1): raise ValueError('invalid elbow arc')
            # Opposite outer/inner surfaces at nine intermediate angular stations.
            # Their midpoint is the specified circular centerline; neither AABB nor
            # an arbitrary isolated point can certify the bend.
            arc_dist=[]
            for t in np.linspace(0,np.pi/2,11)[1:-1]:
                radial=np.array([sign*np.sin(t),np.cos(t),0.])
                for offset in (-r,r):
                    arc_dist.append(point_triangle_distance(center+(R+offset)*radial,tri))
            bad=closed_edges(tri,weld)
            measures['elbows'].append({'name':e['name'],'join_max_distance':max(jd),'silhouette_max_distance':max(sd),'arc_surface_max_distance':max(arc_dist),'arc_surface_samples':len(arc_dist),'bend_radius':R,'tube_radius':r,'non_two_manifold_edges':bad})
            if max(jd)>tol: fail('elbow-straight join '+e['name'])
            if max(sd)>tol: fail('elbow silhouette '+e['name'])
            if max(arc_dist)>tol: fail('elbow curved centerline/radius '+e['name'])
            if bad: fail('elbow not closed '+e['name'])
    except (KeyError, ValueError, TypeError, IndexError) as exc:
        fail('invalid configuration or geometry: '+str(exc))
    return {'ok':not errors,'errors':errors,'measurements':measures,'scope':'finite 3x3 vertical contact samples per mapped pair; liner/seat and liner/pipe triangle-edge intersections or finite vertex-to-triangle proximity (not exact edge-edge proximity); three X sections, two diameter axes and one offset chord per pipe; explicit elbow join/silhouette and 18 paired circular-arc surface samples per elbow; welded edge incidence; no physical, exhaustive silhouette or collision certification'}


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('model',type=Path); ap.add_argument('config',type=Path); args=ap.parse_args()
    try:
        report=validate(load_triangles(args.model),json.loads(args.config.read_text(encoding='utf-8')))
        report['model_sha256']=hashlib.sha256(args.model.read_bytes()).hexdigest()
        report['config_sha256']=hashlib.sha256(args.config.read_bytes()).hexdigest()
    except Exception as exc: report={'ok':False,'errors':[f'{type(exc).__name__}: {exc}']}
    print(json.dumps(report,indent=2)); return 0 if report['ok'] else 1

if __name__=='__main__': sys.exit(main())
