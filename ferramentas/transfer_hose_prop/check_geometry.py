"""Independent swept-shell contract and real surface rays for one concave hollow hose.
Never apply convex-solid tests to the entire tube or fill the lumen with an AABB.
"""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,importlib.util,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
POS_EPS=1e-5

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('hose_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')

def nominal():
    theta=np.arange(49)*math.pi/48
    c=np.concatenate([[[.20,-.40,.012]],np.stack([.20*np.cos(theta),.20*np.sin(theta),np.full(49,.012)],axis=1),[[-.20,-.40,.012]]])
    t=np.concatenate([[[0,1,0]],np.stack([-np.sin(theta),np.cos(theta),np.zeros(49)],axis=1),[[0,-1,0]]])
    up=np.array([0.,0.,1.]);normal=np.cross(t,up);phi=np.arange(16)*2*math.pi/16
    directions=np.cos(phi)[None,:,None]*up+np.sin(phi)[None,:,None]*normal[:,None,:]
    vertices=np.concatenate([(c[:,None,:]+radius*directions).reshape(-1,3) for radius in (.012,.008)])
    rows=[]
    for layer,reverse in ((0,False),(816,True)):
        for ring in range(50):
            for side in range(16):
                a=layer+ring*16+side;b=layer+ring*16+(side+1)%16;d=layer+(ring+1)*16+side;e=layer+(ring+1)*16+(side+1)%16
                rows.extend(((a,e,b),(a,d,e)) if reverse else ((a,b,e),(a,e,d)))
    for ring in (0,50):
        for side in range(16):
            a=ring*16+side;b=ring*16+(side+1)%16
            rows.extend(((a,a+816,b+816),(a,b+816,b)) if ring==0 else ((a,b+816,a+816),(a,b,b+816)))
    return vertices,np.array(rows),c,t

def match_indices(faces):
    v=nominal()[0];pts=faces.reshape(-1,3);mapped=[]
    for start in range(0,len(pts),512):
        dist=np.linalg.norm(pts[start:start+512,None,:]-v[None,:,:],axis=2);mapped.extend(np.argmin(dist,axis=1).tolist())
    return np.array(mapped).reshape(-1,3)

def oriented_key(row):
    a,b,c=map(int,row);return min((a,b,c),(b,c,a),(c,a,b))

def nominal_match(faces):
    v,expected,_,_=nominal();ids=match_indices(faces);distance=np.linalg.norm(faces-v[ids],axis=2)
    actual=Counter(map(oriented_key,ids));required=Counter(map(oriented_key,expected))
    missing=required-actual;extra=actual-required
    good=len(faces)==len(expected) and np.all(distance<=POS_EPS) and not missing and not extra
    return {'passed':bool(good),'nominal_vertices':len(v),'nominal_triangles':len(expected),'mapped_vertices':len(set(ids.reshape(-1).tolist())),'maximum_position_error_m':float(distance.max()),'missing_oriented_triangles':sum(missing.values()),'extra_oriented_triangles':sum(extra.values()),'scope':'All nominal triangle corners and outward/inner/annular winding, cyclic order retained, not convex hull'}

def topology(faces):
    # Micrometre welding is below the 10um nominal position tolerance.
    _,ids=np.unique(np.round(faces.reshape(-1,3),6),axis=0,return_inverse=True);ids=ids.reshape(-1,3);edges=defaultdict(list);neighbors=defaultdict(set)
    for i,row in enumerate(ids):
        for a,b in zip(row,np.roll(row,-1)):
            edges[tuple(sorted((int(a),int(b))))].append((i,1 if a<b else -1));neighbors[int(a)].add(int(b));neighbors[int(b)].add(int(a))
    invalid=sum(len(items)!=2 or sum(sign for _,sign in items)!=0 for items in edges.values())
    seen=set();components=0
    for start in neighbors:
        if start in seen:continue
        components+=1;queue=[start];seen.add(start)
        while queue:
            for other in neighbors[queue.pop()]:
                if other not in seen:seen.add(other);queue.append(other)
    vertices=len(neighbors);euler=vertices-len(edges)+len(faces)
    volume=float(np.sum(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])))/6)
    return {'passed':bool(invalid==0 and components==1 and euler==0 and volume>0),'vertices':vertices,'edges':len(edges),'faces':len(faces),'bad_oriented_edges':invalid,'components':components,'euler':euler,'signed_wall_volume_artist_m3':volume,'weld_m':1e-6,'scope':'Closed connected orientable genus-one wall shell with open lumen, not a capped solid rod or usable fluid capacity'}

def segment_hits(faces,start,end):
    start=np.asarray(start,float);direction=np.asarray(end,float)-start;a=faces[:,0];e1=faces[:,1]-a;e2=faces[:,2]-a
    p=np.cross(np.broadcast_to(direction,e2.shape),e2);det=np.einsum('ij,ij->i',e1,p);ok=np.abs(det)>1e-14;safe=np.where(ok,det,1.)
    d=start-a;u=np.einsum('ij,ij->i',d,p)/safe;q=np.cross(d,e1);v=q@direction/safe;fraction=np.einsum('ij,ij->i',e2,q)/safe
    return np.sort(fraction[ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(fraction>=-1e-7)&(fraction<=1+1e-7)])

def lumen_rays(faces):
    _,_,centers,tangents=nominal();rows=[];up=np.array([0.,0.,1.])
    for i,(c,t) in enumerate(zip(centers,tangents)):
        n=np.cross(t,up)
        for du,dn in ((0,0),(.003,0),(-.003,0),(0,.003),(0,-.003)):
            at=c+du*up+dn*n
            if i==0:start,end=at-t*.01,at+t*.02
            elif i==50:start,end=at-t*.02,at+t*.01
            else:start,end=at-t*.003,at+t*.003
            hit=segment_hits(faces,start,end);rows.append({'ring':i,'offset':[du,dn],'passed':len(hit)==0})
    return rows

def wall_rays(faces):
    _,_,centers,tangents=nominal();rows=[];up=np.array([0.,0.,1.])
    for i,(c,t) in enumerate(zip(centers,tangents)):
        n=np.cross(t,up)
        for side in range(0,16,2):
            phi=(side+.5)*2*math.pi/16;rad=math.cos(phi)*up+math.sin(phi)*n;at=c
            # Move off an annular end plane so wall rays test walls, not end rings.
            if i==0:at=c+t*.001
            elif i==50:at=c-t*.001
            hits=segment_hits(faces,at+rad*.020,at)
            radii=.020*(1-hits);expected=[r*math.cos(math.pi/16) for r in (.012,.008)]
            good=all(np.any(abs(radii-value)<POS_EPS) for value in expected)
            rows.append({'ring':i,'sector':side,'passed':bool(good)})
    return rows

def gap_rays(faces):
    rows=[]
    for x,y in itertools.product((-.12,-.06,0,.06,.12),(-.30,-.20,-.10,0,.06)):
        hit=segment_hits(faces,[x,y,-.01],[x,y,.034]);rows.append({'x':x,'y':y,'passed':len(hit)==0})
    return rows

def box(lo,hi):
    v=np.array(list(itertools.product(*zip(lo,hi))));idx=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]];return v[idx]

def end_disc(end):
    _,_,c,t=nominal();center=c[end];n=np.cross(t[end],[0,0,1]);ring=[center+.008*(math.cos(p)*np.array([0,0,1])+math.sin(p)*n) for p in np.arange(16)*2*math.pi/16]
    return np.array([[center,ring[i],ring[(i+1)%16]] for i in range(16)])

def inspect(nodes):
    if len(nodes)!=1 or nodes[0][0]!='loose u-shaped hollow tube':return {'passed':False,'errors':['Expected one exact named continuous hose mesh']}
    f=nodes[0][1];errors=[];match=nominal_match(f);shell=topology(f)
    if not match['passed']:errors.append('Nominal swept shell differs')
    if not shell['passed']:errors.append('Wall topology/winding invalid')
    lumen=lumen_rays(f);walls=wall_rays(f);gap=gap_rays(f)
    if not all(r['passed'] for r in lumen):errors.append('Lumen center/offset tangent segment blocked')
    if not all(r['passed'] for r in walls):errors.append('Expected inner and outer wall hits missing')
    if not all(r['passed'] for r in gap):errors.append('U-arm gap blocked')
    low=f.min(axis=(0,1));high=f.max(axis=(0,1));expected=np.array([.424,.612,.024])
    datum=bool(abs(low[2])<=POS_EPS and np.allclose(high-low,expected,atol=POS_EPS,rtol=0))
    if not datum:errors.append('Wrong artist bounds/datum')
    return {'passed':not errors,'errors':errors,'nominal_match':match,'topology':shell,'lumen_rays':lumen,'wall_rays':walls,'gap_rays':gap,'datum':{'passed':datum,'min':low.tolist(),'max':high.tolist(),'dimensions':(high-low).tolist(),'expected_dimensions':[.424,.612,.024]},'tolerance_m':POS_EPS,'limits':['Exact artistic swept-shell surface and closed genus-one material shell, not a convex body.','51 ring locations with five tangent lumen segments each, 408 radial wall queries and 25 U-gap rays are finite evidence; whole-fluid swept clearance/flow not certified.','Nominal whole-surface matching and both end-annuli exclude filled/capped geometry for this specific fixed pose; no bending simulation.','No fuel compatibility/pressure/flow/use instructions/engineering/fire/safety certification; aesthetic approval/Godot/collision/icon/integration pending.']}

def controls(nodes):
    if len(nodes)!=1:return {'passed':False,'checks':{'inventory':False}}
    f=nodes[0][1];blocked=[np.concatenate([f,end_disc(end)]) for end in (0,50)]
    checks={'removed_triangle':not topology(f[1:])['passed'],'duplicate_triangle':not topology(np.concatenate([f,f[:1]]))['passed'],'reversed_triangle':not nominal_match(np.concatenate([f[:1,::-1],f[1:]]))['passed']}
    for end,changed in zip((0,50),blocked):checks['capped_end_'+str(end)]=any(not r['passed'] for r in lumen_rays(changed) if r['ring']==end)
    block=box([-.02,-.20,0],[.02,-.10,.024]);checks['gap_blocker']=any(not r['passed'] for r in gap_rays(np.concatenate([f,block])))
    checks['gap_blocker_removed']=all(r['passed'] for r in gap_rays(f))
    checks['raised_nominal']=not nominal_match(f+[0,0,.002])['passed'];checks['buried_nominal']=not nominal_match(f-[0,0,.002])['passed']
    return {'passed':all(checks.values()),'checks':checks,'scope':'Actual concave triangles, oriented topology and finite lumen/gap controls; no convex hull'}

def main():
    path=Path(sys.argv[1]);r=inspect(g.collect(path));r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();print(json.dumps(r,allow_nan=False));return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
