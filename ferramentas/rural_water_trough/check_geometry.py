"""Audit exported trough triangles, in authored Z-up metres; no model changes."""
import hashlib, itertools, json, sys
from pathlib import Path
from collections import Counter
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
import importlib.util
spec=importlib.util.spec_from_file_location('trough_geometry_common',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
EPS=1e-5

def cross2(a,b): return float(a[0]*b[1]-a[1]*b[0])
def cliparea(a,b):
    orient=1 if cross2(b[1]-b[0],b[2]-b[0])>0 else -1
    poly=list(a)
    for c,d in zip(b,np.roll(b,-1,axis=0)):
        if not poly:return 0.
        out=[];prev=poly[-1];pv=orient*cross2(d-c,prev-c)
        for p in poly:
            v=orient*cross2(d-c,p-c)
            if (v>=-1e-12)!=(pv>=-1e-12):out.append(prev+(p-prev)*pv/(pv-v))
            if v>=-1e-12:out.append(p)
            prev,pv=p,v
        poly=out
    return abs(sum(cross2(a,b) for a,b in zip(poly,poly[1:]+poly[:1])))/2 if len(poly)>2 else 0.

def normals(f):
    n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]); length=np.linalg.norm(n,axis=1)
    return n,length

def shell(f):
    if not len(f) or not np.isfinite(f).all():return False
    n,l=normals(f)
    if np.any(l<1e-10):return False
    pts=np.rint(f/EPS).astype(np.int64); edges=Counter()
    for tri in pts:
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):edges[(tuple(a),tuple(b))]+=1
    if any(v!=1 or edges.get((b,a),0)!=1 for (a,b),v in edges.items()):return False
    volume=float(np.einsum('ij,ij->i',f[:,0],np.cross(f[:,1],f[:,2])).sum()/6)
    return volume>1e-9

def coplanar(a,b):
    a=np.round(a/EPS)*EPS;b=np.round(b/EPS)*EPS
    na,la=normals(a);nb,lb=normals(b)
    if np.any(la<1e-10) or np.any(lb<1e-10):return float('inf'),0.
    na/=la[:,None];nb/=lb[:,None];same=opposed=0.
    for ta,n in zip(a,na):
        for tb,m in zip(b,nb):
            dot=n@m
            if abs(dot)<1-1e-7 or np.max(np.abs((tb-ta[0])@n))>EPS:continue
            drop=int(np.argmax(abs(n)));axes=[i for i in range(3) if i!=drop]
            area=cliparea(ta[:,axes],tb[:,axes])/abs(n[drop])
            if area>1e-8:
                if dot>0:same+=area
                else:opposed+=area
    return same,opposed

def inspect(nodes):
    checks={}; detail={}
    names=['continuous_basin','transverse_sleeper_l','transverse_sleeper_r']
    mapping={name:f for name,f in nodes}
    checks['exact_three_named_meshes']=len(nodes)==3 and set(mapping)==set(names)
    if not checks['exact_three_named_meshes']:return {'passed':False,'checks':checks,'details':detail}
    basin,L,R=(mapping[n] for n in names)
    for name,f in zip(names,(basin,L,R)):checks['closed_oriented_shell_'+name]=shell(f)
    checks['triangle_count_308']=sum(len(f) for f in (basin,L,R))==308
    # Complete rectangle footprints compared against union of basin underside triangles.
    for label,foot in [('l',L),('r',R)]:
        lo=foot.min(axis=(0,1));hi=foot.max(axis=(0,1));n,_=normals(basin)
        under=[t for t,v in zip(basin,n) if v[2]<-1e-10 and np.max(abs(t[:,2]-.14))<EPS]
        x0,y0=lo[:2];x1,y1=hi[:2]
        rect=np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
        cover=sum(cliparea(t[:,:2],rect[[0,1,2]])+cliparea(t[:,:2],rect[[0,2,3]]) for t in under)
        area=(x1-x0)*(y1-y0)
        expected_lo=np.array([-.80 if label=='l' else .58,-.39,0])
        expected_hi=np.array([-.58 if label=='l' else .80,.39,.14])
        checks['nominal_sleeper_'+label]=bool(np.all(abs(lo-expected_lo)<EPS) and np.all(abs(hi-expected_hi)<EPS))
        checks['ground_datum_'+label]=abs(lo[2])<EPS
        checks['interface_plane_'+label]=abs(hi[2]-.14)<EPS and abs(basin[:,:,2].min()-.14)<EPS
        area_tolerance=2*((x1-x0)+(y1-y0))*EPS
        checks['footprint_covered_'+label]=area>1e-8 and abs(cover-area)<area_tolerance
        # Each corner is grounded on a real downward-facing support face.
        nf,_=normals(foot); ground=foot[nf[:,2]<-1e-10]
        checks['ground_four_corners_'+label]=all(any(abs(z)<EPS for z in g.heights(ground,x,y)) for x in (x0,x1) for y in (y0,y1))
        detail['interface_'+label]={'area_m2':float(area),'covered_m2':float(cover),'area_tolerance_m2':float(area_tolerance),'bottom_z':float(lo[2]),'top_z':float(hi[2])}
    pairs=list(itertools.combinations(nodes,2));detail['external_pairs']={}
    for (an,a),(bn,b) in pairs:
        lo=np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)));hi=np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))
        separated=bool(np.any(hi-lo<=EPS));same,opposed=coplanar(a,b) if np.all(hi>=lo-EPS) else (0.,0.)
        key=an+' / '+bn
        checks['no_positive_volume_'+key]=separated
        checks['no_same_facing_overlap_'+key]=same<1e-8
        if 'continuous_basin' in key:checks['opposed_contact_'+key]=opposed>1e-8
        detail['external_pairs'][key]={'axis_separated_or_touching':separated,'same_facing_area_m2':same,'opposed_area_m2':opposed}
    allfaces=np.concatenate([basin,L,R])
    for label,x,y in [('center',0,0),('near_end',1.02,0),('rim',1.15,0)]:
        hits=sorted(set(round(float(z),5) for z in g.heights(allfaces,x,y)))
        detail['vertical_hits_'+label]=hits
        if label!='rim':checks['open_cavity_'+label]=any(abs(z-.27)<EPS for z in hits) and any(abs(z-.14)<EPS for z in hits) and not any(z>.27+EPS for z in hits)
        else:checks['rim_hit']=any(abs(z-.65)<EPS for z in hits)
    # Horizontal ray at the center across the wall: swap Y/Z and trace along y.
    perm=allfaces[:,:,[0,2,1]]
    hits=sorted(set(round(float(y),5) for y in g.heights(perm,0,.45)))
    detail['wall_horizontal_hits_y']=hits
    checks['both_side_wall_hits']=all(any(abs(y-v)<EPS for y in hits) for v in (-.425,-.325,.325,.425))
    checks['wall_to_wall_clear_at_center']=not any(-.325+EPS<y<.325-EPS for y in hits)
    # First downward hits must be the interior floor, with a separate underside
    # at .14 m; all samples query the complete assembly, not a named floor alone.
    samples=[]
    points=[(float(x),float(y)) for x in np.linspace(-1.02,1.02,9) for y in np.linspace(-.25,.25,5)]
    for sx,sy in itertools.product((-1,1),repeat=2):
        points.append((sx*(.98+.09/np.sqrt(2)),sy*(.205+.09/np.sqrt(2))))
    for x,y in points:
        zs=g.heights(allfaces,x,y)
        passed=bool(len(zs) and abs(max(zs)-.27)<EPS and any(abs(z-.14)<EPS for z in zs))
        samples.append({'x':x,'y':y,'passed':passed})
    detail['cavity_samples']=samples
    checks['distributed_floor_and_underside']=all(row['passed'] for row in samples)
    rim_points=[(float(x),y) for x in (-.9,0,.9) for y in (-.375,.375)]
    rim_points += [(x,0.) for x in (-1.15,1.15)]
    rim_points += [(sx*(1.+.16/np.sqrt(2)),sy*(.225+.16/np.sqrt(2))) for sx,sy in itertools.product((-1,1),repeat=2)]
    rim=[]
    for x,y in rim_points:
        zs=g.heights(allfaces,x,y)
        rim.append({'x':x,'y':y,'passed':bool(len(zs) and abs(max(zs)-.65)<EPS)})
    detail['rim_samples']=rim
    checks['distributed_rim']=all(row['passed'] for row in rim)
    return {'passed':all(checks.values()),'checks':checks,'details':detail,'tolerance_m':EPS,'scope':'Finite sampled cavity, flat interface coverage and welded shells; no exhaustive self-intersection, physical certification, UV/tangent, engine or visual acceptance.'}

def main():
    result={'passed':False,'sha256':None,'errors':[]}
    try:
        if len(sys.argv)!=2:raise ValueError('usage: check_geometry.py explicit.glb')
        path=Path(sys.argv[1]);result['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
        result.update(inspect(g.collect(path)))
    except Exception as e:result['errors'].append(type(e).__name__+': '+str(e))
    print(json.dumps(result,allow_nan=False,default=lambda x: x.item() if isinstance(x,np.generic) else (_ for _ in ()).throw(TypeError(type(x).__name__))))
    return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
