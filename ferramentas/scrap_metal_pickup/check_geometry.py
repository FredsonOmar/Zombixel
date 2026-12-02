"""Independent nominal surfaces for three grounded offcuts; never convexify L/tube."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
EPS=1e-5

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('scrap_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
hose=load('scrap_surface_queries',ROOT/'ferramentas/transfer_hose_prop/check_geometry.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('scrap_contact_utils',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
PLATE=np.array([[-.20,-.10],[0,-.10],[.02,-.08],[.02,.08],[0,.10],[-.20,.10],[-.22,.08],[-.22,-.08]])
ANGLE=np.array([[.13,0],[.19,0],[.19,.006],[.136,.006],[.136,.050],[.13,.050]])

def earclip(poly):
    # Independent 2D simple CCW polygon triangulation, no bpy/producer import.
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    ids=list(range(len(poly)));rows=[]
    while len(ids)>3:
        found=False
        for k,b in enumerate(ids):
            a,c=ids[k-1],ids[(k+1)%len(ids)];pa,pb,pc=poly[[a,b,c]]
            if cross(pb-pa,pc-pb)<=1e-12:continue
            inside=False
            for i in ids:
                if i in (a,b,c):continue
                p=poly[i]
                if min(cross(pb-pa,p-pa),cross(pc-pb,p-pb),cross(pa-pc,p-pc))>=-1e-12:inside=True;break
            if inside:continue
            rows.append((a,b,c));ids.pop(k);found=True;break
        if not found:raise ValueError('Cannot triangulate nominal polygon')
    rows.append(tuple(ids));return rows

def nominal(name):
    if name in ('plate','angle'):
        p=PLATE if name=='plate' else ANGLE
        if name=='plate':v=np.array([(x,y,z) for z in (0,.006) for x,y in p])
        else:v=np.array([(x,y,z) for x in (-.10,.12) for y,z in p])
        n=len(p);faces=[]
        for row in earclip(p):faces.extend((tuple(reversed(row)),tuple(i+n for i in row)))
        for i in range(n):faces.append((i,(i+1)%n,(i+1)%n+n,i+n))
        expected_euler=2
    elif name=='tube':
        n=24;v=np.array([(x,-.04+r*math.cos(2*math.pi*j/n),.020+r*math.sin(2*math.pi*j/n)) for x in (.07,.25) for r in (.020,.014) for j in range(n)]);faces=[]
        for j in range(n):
            k=(j+1)%n;a,b,c,d=j,k,2*n+k,2*n+j;ia,ib,ic,id=n+j,n+k,3*n+k,3*n+j
            faces.extend(((a,b,c,d),(ia,id,ic,ib),(a,ia,ib,b),(d,c,ic,id)))
        expected_euler=0
    else:raise ValueError(name)
    polys=[v[list(row)] for row in faces]
    return v,polys,expected_euler

def surfaces(name,faces):
    vertices,polys,_=nominal(name);actual=np.unique(faces.reshape(-1,3),axis=0)
    distance=np.linalg.norm(actual[:,None,:]-vertices[None,:,:],axis=2)
    good=len(actual)==len(vertices) and np.all(np.min(distance,axis=1)<EPS) and np.all(np.min(distance,axis=0)<EPS)
    normals=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]);lengths=np.linalg.norm(normals,axis=1)
    if np.any(lengths<1e-12):return {'passed':False,'errors':['Degenerate triangle'],'patches':[]}
    normals/=lengths[:,None];sat=common.helper();patches=[];covered_actual=np.zeros(len(faces))
    for k,poly in enumerate(polys):
        normal=np.cross(poly[1]-poly[0],poly[2]-poly[0]);normal/=np.linalg.norm(normal);drop=int(np.argmax(abs(normal)));axes=[i for i in range(3) if i!=drop]
        tris=[poly[[0,i,i+1]] for i in range(1,len(poly)-1)]
        required=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))*.5 for t in tris)
        perimeter=sum(np.linalg.norm(b-a) for a,b in zip(poly,np.roll(poly,-1,axis=0)));tol=perimeter*EPS
        selected=np.flatnonzero((normals@normal>1-1e-6)&(np.max(abs((faces-poly[0])@normal),axis=1)<EPS))
        amount=0.
        for i in selected:
            area=sum(sat.intersection_area(faces[i][:,axes],t[:,axes])/abs(normal[drop]) for t in tris)
            amount+=area;covered_actual[i]+=area
        passed=abs(amount-required)<=tol;good=good and passed
        patches.append({'patch':k,'passed':bool(passed),'normal':normal.tolist(),'required_area_m2':float(required),'covered_area_m2':float(amount),'tolerance_m2':float(tol)})
    own_area=lengths*.5
    # Every actual triangle must be on exactly the declared oriented surfaces.
    own_ok=np.all(abs(covered_actual-own_area)<=np.maximum(1e-10,3*EPS*np.sqrt(own_area)))
    return {'passed':bool(good and own_ok),'vertices':len(actual),'expected_vertices':len(vertices),'triangles':len(faces),'all_actual_surfaces_covered':bool(own_ok),'maximum_vertex_error_m':float(np.min(distance,axis=1).max()),'patches':patches}

def topology(name,faces):
    r=hose.topology(faces);euler=nominal(name)[2]
    r['passed']=r['bad_oriented_edges']==0 and r['components']==1 and r['euler']==euler and r['signed_wall_volume_artist_m3']>0
    r['expected_euler']=euler;r['scope']='Actual welded oriented shell; tube genus-one, other closed prisms genus-zero; no whole-convex-hull test'
    return r

def tube_rays(faces):
    rows=[]
    for y,z in ((-.04,.020),(-.037,.020),(-.043,.020),(-.04,.023),(-.04,.017)):
        hits=hose.segment_hits(faces,[.06,y,z],[.26,y,z]);rows.append({'kind':'lumen','y':y,'z':z,'passed':len(hits)==0})
    for x in (.08,.12,.17,.22,.24):
        for i in range(24):
            a=(i+.5)*2*math.pi/24;d=np.array([0,math.cos(a),math.sin(a)]);c=np.array([x,-.04,.020]);hits=hose.segment_hits(faces,c+d*.025,c);radii=.025*(1-hits)
            ok=all(np.any(abs(radii-r*math.cos(math.pi/24))<EPS) for r in (.020,.014));rows.append({'kind':'walls','x':x,'sector':i,'passed':bool(ok)})
    return rows

def notch_rays(faces):
    rows=[]
    for y,z in itertools.product((.145,.165,.18),(.015,.03,.045)):
        hits=hose.segment_hits(faces,[-.12,y,z],[.14,y,z]);rows.append({'y':y,'z':z,'passed':len(hits)==0})
    return rows

def base_checks(name,faces):
    if name=='plate':xy=list(PLATE)+[[-.10,0]]
    elif name=='angle':xy=list(itertools.product((-.10,0,.12),(.13,.16,.19)))
    else:xy=[(x,-.04) for x in (.07,.12,.20,.25)]
    # Validate nominal surfaces first; use quantized exported contour only for boundary coordinates.
    points=np.unique(faces.reshape(-1,3),axis=0);rows=[]
    for x,y in xy:
        if name!='tube':
            low=points[abs(points[:,2]-points[:,2].min())<EPS]
            nearest_x=low[np.argmin(abs(low[:,0]-x)),0];nearest_y=low[np.argmin(abs(low[:,1]-y)),1]
            if abs(nearest_x-x)<EPS:x=nearest_x
            if abs(nearest_y-y)<EPS:y=nearest_y
        hits=g.heights(faces,float(x),float(y));z=float(min(hits)) if len(hits) else None
        rows.append({'x':float(x),'y':float(y),'z':z,'passed':z is not None and abs(z)<EPS})
    return rows

def inspect(nodes):
    if len(nodes)!=3 or set(dict(nodes))!={'plate','angle','tube'}:return {'passed':False,'errors':['Expected plate/angle/tube exact inventory']}
    by=dict(nodes);errors=[];shapes={n:surfaces(n,f) for n,f in nodes};shells={n:topology(n,f) for n,f in nodes}
    if not all(r['passed'] for r in shapes.values()):errors.append('Nominal oriented surface coverage differs')
    if not all(r['passed'] for r in shells.values()):errors.append('Closed oriented topology invalid')
    # All three actual AABBs are separated, so exclude inter-piece intersection without convexifying.
    separation=[]
    for (a,f),(b,other) in itertools.combinations(nodes,2):
        delta=np.maximum(f.min(axis=(0,1))-other.max(axis=(0,1)),other.min(axis=(0,1))-f.max(axis=(0,1)));ok=np.any(delta>EPS)
        separation.append({'pieces':[a,b],'passed':bool(ok),'axis_gaps_m':delta.tolist()})
    if not all(r['passed'] for r in separation):errors.append('Required separate pieces overlap or touch')
    all_faces=np.concatenate([f for _,f in nodes]);tube=tube_rays(all_faces);notch=notch_rays(all_faces);datum={n:base_checks(n,f) for n,f in nodes}
    if not all(r['passed'] for r in tube+notch):errors.append('Tube lumen/walls or L-notch failed')
    if not all(r['passed'] for rows in datum.values() for r in rows):errors.append('Offcut authoring datum failed')
    span=all_faces.max(axis=(0,1))-all_faces.min(axis=(0,1))
    if not np.allclose(span,[.47,.29,.05],atol=EPS,rtol=0):errors.append('Wrong artistic envelope')
    return {'passed':not errors,'errors':errors,'shapes':shapes,'topology':shells,'separation':separation,'datum':datum,'tube_rays':tube,'notch_rays':notch,'dimensions':span.tolist(),'tolerance_m':EPS,'limits':['One visual scrap resource grouping, three separate grounded pieces, not new functional inventory items or loot quantity.','Actual concave L-profile and annular tube surfaces/topology checked, no convex hull filling holes.','Finite datum/lumen/wall/notch evidence and nominal patches do not certify load/engineering/safety/physics.','Analytical uniform finishes; human approval/Godot/icon/loot integration pending.']}

def end_disc(x):
    center=np.array([x,-.04,.020]);ring=[center+[0,.014*math.cos(a),.014*math.sin(a)] for a in np.arange(24)*2*math.pi/24]
    return np.array([[center,ring[i],ring[(i+1)%24]] for i in range(24)])

def controls(nodes):
    by=dict(nodes)
    if set(by)!={'plate','angle','tube'}:return {'passed':False,'checks':{'inventory':False}}
    f=by['tube'];checks={}
    for n,faces in nodes:
        checks[n+'_removed_triangle']=not topology(n,faces[1:])['passed']
        checks[n+'_duplicate_triangle']=not topology(n,np.concatenate([faces,faces[:1]]))['passed']
        checks[n+'_reversed_triangle']=not surfaces(n,np.concatenate([faces[:1,::-1],faces[1:]]))['passed']
        for dz in (.002,-.002):checks[n+'_datum_'+str(dz)]=not all(r['passed'] for r in base_checks(n,faces+[0,0,dz]))
    for x in (.07,.25):checks['tube_cap_'+str(x)]=any(not r['passed'] for r in tube_rays(np.concatenate([f,end_disc(x)])) if r['kind']=='lumen')
    block=hose.box([-.10,.14,.01],[.12,.185,.05]);allf=np.concatenate([f for _,f in nodes]);checks['notch_blocker']=any(not r['passed'] for r in notch_rays(np.concatenate([allf,block])));checks['notch_blocker_removed']=all(r['passed'] for r in notch_rays(allf))
    return {'passed':all(checks.values()),'checks':checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();print(json.dumps(r,allow_nan=False));return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
