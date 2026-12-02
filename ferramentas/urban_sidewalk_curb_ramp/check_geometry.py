"""Parent-only artistic street acceptance; never read/imported by producer.
Explicit triangle identity for top/underside; oriented plane area and closed
winding on boundary walls. Not convex-hull or accessibility certification.
"""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,itertools,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];EPS=1e-5

def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
g=load('curb_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
SEAMS=(-3.75,-2.5,-1.25,0.,1.25,2.5,3.75)

def axes():
    xs=sorted({-5.,5.,-1.5,-1.,1.,1.5,*[c+d for c in SEAMS for d in (-.008,0,.008)]})
    ys=sorted({-5.,5.,-4.5,4.5,-3.2,3.2,-3.04,3.04,-3.,3.,*[s+d for s in (-4.1,4.1) for d in (-.008,0,.008)]})
    return np.array(xs),np.array(ys)

def height(x,y):
    # Separate expression of intended base + cross section + central depression.
    ay=abs(y);h=min(.15,max(0.,ay-3.)*3.75)
    fx=np.clip(3.-2.*abs(x),0.,1.);fy=np.clip((4.5-ay)/1.3,0.,1.)
    retention=1.-fx*fy
    groove=max((max(0.,1.-abs(x-c)/.008) for c in SEAMS),default=0.)
    if ay>3.2:depth=max(.009*groove,.009*max(max(0.,1.-abs(y+4.1)/.008),max(0.,1.-abs(y-4.1)/.008)))
    elif ay>3.04:depth=.004*groove
    else:depth=0.
    return .08+h*retention*(1.-depth/.15)

def nominal():
    xs,ys=axes();v=np.array([(x,y,height(x,y)) for x in xs for y in ys]);n=len(ys);faces=[]
    for i,j in itertools.product(range(len(xs)-1),range(len(ys)-1)):
        a=i*n+j;faces.extend(((a,a+n,a+n+1),(a,a+n+1,a+1)))
    faces=np.asarray(faces,int);return v,faces,xs,ys

def key(t):
    t=tuple(map(int,t));return min(t,t[1:]+t[:1],t[2:]+t[:2])
def depressions(f):
    rows=[]
    for y in (-3.2,3.2):
        for x in (-.7,.3,.7):
            hits=g.heights(f,x,y);h=float(max(hits)) if len(hits) else None
            rows.append({'x':x,'y':y,'height_m':h,'expected_m':.08,'passed':h is not None and abs(h-.08)<EPS})
    return {'passed':all(r['passed'] for r in rows),'samples':rows,'scope':'Six finite probes at two opposed lowered curbs, no accessibility/grade/slope certification'}

def inspect(nodes):
    if len(nodes)!=1:return {'passed':False,'errors':['Expected one assembled street mesh node'],'mesh_nodes':len(nodes)}
    name,f=nodes[0];v,expected,xs,ys=nominal();allv=np.concatenate([v,v*np.array([1,1,0])]);flat=f.reshape(-1,3);ids=[];maxerror=0.
    for p in np.array_split(flat,max(1,(len(flat)+255)//256)):
        d=np.sum((p[:,None,:]-allv[None,:,:])**2,axis=2);i=np.argmin(d,axis=1);ids.extend(i.tolist());maxerror=max(maxerror,float(np.sqrt(d[np.arange(len(p)),i].max())))
    ids=np.asarray(ids,int).reshape(-1,3);cross=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);mag=np.linalg.norm(cross,axis=1);norm=cross/np.maximum(mag[:,None],1e-30)
    top=norm[:,2]>1e-6;bottom=norm[:,2]<-1e-6;side=~(top|bottom);errors=[]
    if maxerror>EPS or len(set(ids.reshape(-1)))!=len(allv):errors.append('Nominal vertices/positions differ')
    wanted=Counter(key(t) for t in expected);actual=Counter(key(t) for t in ids[top])
    if wanted!=actual:errors.append('Top oriented triangles differ from artistic profile')
    wanted_bottom=Counter(key(tuple(reversed(t+len(v)))) for t in expected);actual_bottom=Counter(key(t) for t in ids[bottom])
    if wanted_bottom!=actual_bottom:errors.append('Underside oriented triangles differ')
    boundary=[]
    for axis,sign in ((0,-1),(0,1),(1,-1),(1,1)):
        mask=side & (norm[:,axis]*sign>1-1e-6) & (np.max(abs(f[:,:,axis]-sign*5.),axis=1)<EPS)
        actualarea=float((mag[mask]*.5).sum())
        if axis==0:coordinates=ys;heights=[height(sign*5.,y) for y in ys]
        else:coordinates=xs;heights=[height(x,sign*5.) for x in xs]
        area=sum((b-a)*(c+d)*.5 for a,b,c,d in zip(coordinates,coordinates[1:],heights,heights[1:]))
        ok=abs(actualarea-area)<EPS*25;boundary.append({'axis':axis,'sign':sign,'nominal_area_m2':float(area),'actual_area_m2':actualarea,'passed':bool(ok)})
    if not all(r['passed'] for r in boundary) or sum(np.count_nonzero(side & (norm[:,axis]*sign>1-1e-6)) for axis,sign in ((0,-1),(0,1),(1,-1),(1,1)))!=np.count_nonzero(side):errors.append('Boundary closure planes or area differ')
    edges=Counter()
    for tri in ids:
        for a,b in zip(tri,np.roll(tri,-1)):edges[(int(a),int(b))]+=1
    bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items());volume=float(np.einsum('ij,ij->i',f[:,0],np.cross(f[:,1],f[:,2])).sum()/6)
    if bad or volume<=0 or np.any(mag<1e-12):errors.append('Closed outward shell failed')
    if abs(float(f[:,:,2].min()))>EPS:errors.append('Absolute underside datum differs')
    lowered=depressions(f)
    if not lowered['passed']:errors.append('Two opposed curb depressions missing')
    old=g.collect(ROOT/'assets/environment_3d/urban_street_kit/straight/model.glb')[0][1];mouth=[]
    for x,y in itertools.product((-4.9999,4.9999),(-4.9,-4.,-3.1,-2.9,0.,2.9,3.1,4.,4.9)):
        a=g.heights(f,x,y);b=g.heights(old,x,y);ok=len(a)>0 and len(b)>0 and abs(max(a)-max(b))<EPS
        mouth.append({'x':x,'y':y,'passed':bool(ok)})
    if not all(r['passed'] for r in mouth):errors.append('Original kit mouths no longer match at declared samples')
    return {'passed':not errors,'errors':errors,'mesh_nodes':1,'triangles':len(f),'top_triangles':int(top.sum()),'underside_triangles':int(bottom.sum()),'boundary_triangles':int(side.sum()),'nominal_vertices':len(allv),'max_position_error_m':maxerror,'boundary_planes':boundary,'bad_oriented_edges':bad,'signed_volume_m3':volume,'datum_m':float(f[:,:,2].min()),'depressions':lowered,'mouth_samples':mouth,'dimensions_artist_m':(f.max(axis=(0,1))-f.min(axis=(0,1))).tolist(),'tolerance_m':EPS,'limitations':['Closed nonconvex artistic street module. No SAT/filled convex hull used.','All top and underside triangles/vertex positions and boundary-plane areas checked; mouth comparison at18finite samples.','No certification of accessibility, traffic, drainage, actual placement, collision, native-engine or human appearance.']}
if __name__=='__main__':
    p=Path(sys.argv[1]);r=inspect(g.collect(p));r['sha256']=hashlib.sha256(p.read_bytes()).hexdigest();print(json.dumps(r,allow_nan=False));sys.exit(0 if r['passed'] else 1)
