"""Convex SAT and specific rail ends on the exported triangles, in metres."""
import numpy as np
E = 2e-5

def unit(v):
    n = np.linalg.norm(v)
    return v/n if n > 1e-10 else None

def axes(ts):
    t=np.asarray(ts,dtype=float); vertices=np.unique(t.reshape(-1,3),axis=0)
    normals=[]; edges=[]
    def add(seq, v):
        v=unit(v)
        if v is not None and not any(abs(np.dot(v,x))>1-1e-9 for x in seq): seq.append(v)
    for tri in t:
        n=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
        if n is None: raise ValueError('degenerate face')
        if np.max((vertices-tri[0])@n)>E: raise ValueError('nonconvex or incorrectly wound shell')
        add(normals,n)
        for i in range(3): add(edges,tri[(i+1)%3]-tri[i])
    return vertices,normals,edges

def sat(a,b):
    av,an,ae=axes(a); bv,bn,be=axes(b)
    candidates=an+bn+[np.cross(x,y) for x in ae for y in be]
    min_overlap=float('inf'); separating=None
    for axis in candidates:
        u=unit(axis)
        if u is None: continue
        ap=av@u;bp=bv@u
        overlap=min(ap.max(),bp.max())-max(ap.min(),bp.min())
        if overlap<min_overlap: min_overlap=float(overlap);separating=u.tolist()
    return {'penetrates':min_overlap>E,'minimum_overlap':min_overlap,'axis':separating}

def rail_end(g,objs,rail,pillar,axis,positive):
    if not objs.get(rail) or not objs.get(pillar): return False
    return g.contact_probe(objs[pillar],objs[rail],axis) if positive else g.contact_probe(objs[rail],objs[pillar],axis)


def cross2(a,b):
    return float(a[0]*b[1]-a[1]*b[0])

def area(poly):
    return abs(sum(cross2(poly[i],poly[(i+1)%len(poly)]) for i in range(len(poly))))/2 if len(poly)>=3 else 0.0

def clip(subject, clipper):
    """Convex polygon clipping without expanding either footprint."""
    out=[np.asarray(p,dtype=float) for p in subject]
    c=[np.asarray(p,dtype=float) for p in clipper]
    if cross2(c[1]-c[0],c[2]-c[0])<0: c.reverse()
    for a,b in zip(c,c[1:]+c[:1]):
        inp=out; out=[]
        if not inp: break
        for p,q in zip(inp,inp[1:]+inp[:1]):
            dp=cross2(b-a,p-a); dq=cross2(b-a,q-a)
            if (dp>=0)!=(dq>=0): out.append(p+(q-p)*(dp/(dp-dq)))
            if dq>=0: out.append(q)
    return out

def face(tris,normal):
    n=unit(np.asarray(normal,dtype=float)); found=[]
    for tri in np.asarray(tris,dtype=float):
        u=unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
        if u is not None and np.dot(u,n)>1-1e-7: found.append(tri)
    return found

def coverage(child,support,normal):
    """Full actual child face coverage by opposite coplanar support triangles.

    Requires disjoint triangles within each face (as exported by this builder).
    Area budget follows perimeter * positional tolerance.
    """
    n=unit(np.asarray(normal,dtype=float)); ca=face(child,n); sb=face(support,-n)
    if not ca or not sb: return {'passed':False,'reason':'missing opposing faces'}
    drop=int(np.argmax(abs(n))); keep=[i for i in range(3) if i!=drop]; scale=float(abs(n[drop]))
    # The selected faces must each be planar and on the same plane.
    plane=float(np.dot(ca[0][0],n)); deviations=[float(np.dot(p,n)-plane) for t in ca+sb for p in t]
    gap=max(abs(x) for x in deviations)
    a2=[t[:,keep] for t in ca]; b2=[t[:,keep] for t in sb]
    expected=sum(area(t) for t in a2)/scale
    covered=sum(area(clip(a,b)) for a in a2 for b in b2)/scale
    edges={}
    for t in ca:
        for i in range(3):
            a,b=t[i],t[(i+1)%3]; key=tuple(sorted((tuple(a),tuple(b))))
            edges[key]=edges.get(key,0)+1
    perimeter=sum(float(np.linalg.norm(np.asarray(a)-np.asarray(b))) for (a,b),count in edges.items() if count==1)
    budget=perimeter*E; residual=max(0.,expected-covered)
    return {'passed':gap<=E and expected>0 and residual<=budget,'expected_area':expected,'covered_area':covered,'residual':residual,'area_budget':budget,'max_plane_deviation':gap,'normal':n.tolist()}
