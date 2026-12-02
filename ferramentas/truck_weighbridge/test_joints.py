"""Test convex-solid intersections and same-facing coplanar overlap.
Oppositely oriented contact faces at butt joints are intentional, not z-fighting.
Works on transformed exported triangles; tolerance 1e-5 m, area 1e-8 m².
"""
from pathlib import Path
import hashlib
import itertools
import json
import sys
import numpy as np
import test_geometry as geometry

EPS=1e-5
AREA_EPS=1e-8


def data(faces):
    vertices=np.unique(faces.reshape(-1,3),axis=0)
    normals=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    lengths=np.linalg.norm(normals,axis=1)
    assert np.all(lengths>1e-10),'Degenerate input triangle'
    normals=normals/lengths[:,None]
    assert np.all((vertices@normals.T)-(faces[:,0]*normals).sum(axis=1)<=EPS),'SAT requires convex outward-oriented pieces'
    edges=np.concatenate((faces[:,1]-faces[:,0],faces[:,2]-faces[:,1],faces[:,0]-faces[:,2]))
    edges=edges/np.linalg.norm(edges,axis=1)[:,None]
    return vertices,normals,np.unique(np.round(edges,7),axis=0)


def positive_volume(a,b):
    va,na,ea=data(a);vb,nb,eb=data(b)
    if np.any(np.minimum(va.max(axis=0),vb.max(axis=0))-np.maximum(va.min(axis=0),vb.min(axis=0))<=EPS):return False
    axes=np.concatenate((na,nb,np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3)))
    lengths=np.linalg.norm(axes,axis=1);axes=axes[lengths>1e-8]/lengths[lengths>1e-8,None]
    axes=np.unique(np.round(axes,7),axis=0)
    pa=va@axes.T;pb=vb@axes.T
    return bool(np.all(np.minimum(pa.max(axis=0),pb.max(axis=0))-np.maximum(pa.min(axis=0),pb.min(axis=0))>EPS))


def cross2(a,b):return float(a[0]*b[1]-a[1]*b[0])


def intersection_area(a,b):
    orientation=1 if cross2(b[1]-b[0],b[2]-b[0])>0 else -1
    poly=list(a)
    for c,d in zip(b,np.roll(b,-1,axis=0)):
        if not poly:return 0.
        result=[];previous=poly[-1];vp=orientation*cross2(d-c,previous-c)
        for point in poly:
            value=orientation*cross2(d-c,point-c)
            if (value>=-1e-12)!=(vp>=-1e-12):
                result.append(previous+(point-previous)*(vp/(vp-value)))
            if value>=-1e-12:result.append(point)
            previous,vp=point,value
        poly=result
    return abs(sum(cross2(a,b) for a,b in zip(poly,poly[1:]+poly[:1])))/2 if len(poly)>2 else 0.


def surface_overlaps(a,b):
    # Export transforms can disagree by sub-micrometre FLOAT rounding at
    # an authored butt joint. Compare on the declared positional grid; do
    # not turn a 0.15 micrometre sliver into a claimed modelling defect.
    a=np.round(a/EPS)*EPS;b=np.round(b/EPS)*EPS
    same=opposed=0
    _,na,_=data(a);_,nb,_=data(b)
    for i,ta in enumerate(a):
        for j,tb in enumerate(b):
            dot=float(na[i]@nb[j])
            if abs(dot)<1-1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[x for x in range(3) if x!=drop]
            area=intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])
            if area>AREA_EPS:
                if dot>0:same+=1
                else:opposed+=1
    return same,opposed


def inspect(nodes):
    for _,faces in nodes:data(faces)
    overlaps=[];same_faces=[];contacts=0;pairs=0
    for (name,a),(other,b) in itertools.combinations(nodes,2):
        lo=np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)));hi=np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))
        if np.any(hi<lo-EPS):continue
        pairs+=1
        if positive_volume(a,b):overlaps.append([name,other])
        same,opposed=surface_overlaps(a,b);contacts+=opposed
        if same:same_faces.append({'nodes':[name,other],'triangle_pairs':same})
    return {'convex_pieces':len(nodes),'candidate_pairs':pairs,'positive_volume_pairs':overlaps,
            'same_facing_coplanar_overlaps':same_faces,'opposed_contact_triangle_pairs':contacts,
            'passed':not overlaps and not same_faces}


def tetra(vertices):
    vertices=np.array(vertices,float);center=vertices.mean(axis=0);faces=[]
    for indices in itertools.combinations(range(4),3):
        face=vertices[list(indices)]
        if np.dot(np.cross(face[1]-face[0],face[2]-face[0]),face.mean(axis=0)-center)<0:face=face[::-1]
        faces.append(face)
    return np.array(faces)


def controls():
    a=tetra([[0,0,0],[1,0,0],[0,1,0],[0,0,1]])
    b=tetra([[1,1,1],[0,1,1],[1,0,1],[1,1,0]])
    assert not positive_volume(a,b),'Disjoint sloped solids with overlapping AABBs must pass'
    assert not positive_volume(a,b-1/3),'Opposed sloped contact must pass'
    assert positive_volume(a,b-.4),'Sloped positive-volume overlap must fail'
    assert positive_volume(a,a),'Identical duplicated piece must fail'
    assert surface_overlaps(a,a)[0]>0,'Same-facing coplanar duplicate must fail'
    assert surface_overlaps(a,b-1/3)[0]==0 and surface_overlaps(a,b-1/3)[1]>0,'Opposed contact must not be classified as same-facing overlap'
    assert surface_overlaps(a,b-1/3+1e-8)[0]==0,'Sub-tolerance FLOAT contact drift must not fail'
    assert surface_overlaps(a,a+np.array([0,0,0]))[0]>0,'Quantization must still reject exact duplicate surfaces'
    return 8


def main():
    import argparse
    import audit_export as api
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',nargs='?',type=Path,default=api.DEFAULT)
    parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    try:
        count=controls()
        if args.self_test:
            report={'passed':True,'synthetic_controls':count}
        else:
            path=args.model.resolve(); nodes=geometry.collect(path)
            report=inspect(nodes)
            duplicate=inspect(nodes+[('NEGATIVE duplicated first piece',nodes[0][1].copy())])
            if duplicate['passed'] or not duplicate['positive_volume_pairs'] or not duplicate['same_facing_coplanar_overlaps']:
                raise ValueError('real-mesh duplicate control was not rejected')
            report.update(model=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),synthetic_controls=count,real_mesh_duplicate_control_rejected=True,
                          tolerance_m=EPS,area_tolerance_m2=AREA_EPS,scope='Pairwise convex exported solids; opposed contacts accepted. Non-convex pieces rejected, not approximated. Not physics certification.')
    except Exception as exc:
        report={'passed':False,'errors':[str(exc)]}
    print(json.dumps(report,indent=2))
    return 0 if report['passed'] else 1

if __name__=='__main__':sys.exit(main())
