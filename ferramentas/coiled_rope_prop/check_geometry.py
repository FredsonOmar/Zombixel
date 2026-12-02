"""Independent solid spiral/twist contract: nominal faces, caps, topology and gaps.
Never convexify the entire concave coil or treat it as a hollow hose.
"""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
EPS=1e-5

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('rope_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
queries=load('rope_surface_queries',ROOT/'ferramentas/transfer_hose_prop/check_geometry.py')

def nominal():
    theta=np.arange(241)*2*np.pi/96;k=.024/(2*np.pi);r=.04+k*theta
    centers=np.column_stack((r*np.cos(theta),r*np.sin(theta),np.full(241,.00672)))
    tangent=np.column_stack((k*np.cos(theta)-r*np.sin(theta),k*np.sin(theta)+r*np.cos(theta),np.zeros(241)));tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normal=np.cross(tangent,[0.,0.,1.]);phi=np.arange(12)*2*np.pi/12
    rho=.006*(1+.12*np.cos(3*phi[None,:]-np.pi/2-12*theta[:,None]))
    radial=np.cos(phi)[None,:,None]*normal[:,None,:]+np.sin(phi)[None,:,None]*np.array([0.,0.,1.])
    vertices=(centers[:,None,:]+rho[:,:,None]*radial).reshape(-1,3)
    faces=[]
    for ring in range(240):
        for side in range(12):
            p=ring*12+side;q=(ring+1)*12+side;s=ring*12+(side+1)%12;t=(ring+1)*12+(side+1)%12
            faces.extend(((p,q,t),(p,t,s)))
    for side in range(1,11):faces.extend(((0,side,side+1),(2880,2880+side+1,2880+side)))
    return vertices,np.asarray(faces),centers,tangent

def match_indices(faces):
    v=nominal()[0];lookup={};pts=faces.reshape(-1,3)
    for i,p in enumerate(v):lookup.setdefault(tuple(np.round(p,4)),[]).append(i)
    result=[]
    for p in pts:
        candidates=lookup.get(tuple(np.round(p,4)),[])
        if not candidates:candidates=range(len(v))
        candidates=np.asarray(candidates);distance=np.sum((v[candidates]-p)**2,axis=1);result.append(int(candidates[np.argmin(distance)]))
    return np.asarray(result).reshape(-1,3)

def nominal_match(faces):
    vertices,expected,_,_=nominal();ids=match_indices(faces);distance=np.linalg.norm(faces-vertices[ids],axis=2)
    actual=Counter(map(queries.oriented_key,ids));required=Counter(map(queries.oriented_key,expected));missing=required-actual;extra=actual-required
    return {'passed':bool(len(faces)==len(expected) and np.all(distance<EPS) and not missing and not extra),'nominal_vertices':len(vertices),'nominal_triangles':len(expected),'mapped_vertices':len(set(ids.reshape(-1).tolist())),'maximum_position_error_m':float(distance.max()),'missing_oriented_triangles':sum(missing.values()),'extra_oriented_triangles':sum(extra.values()),'scope':'Complete independent artistic planar spiral with shallow three-lobed traveling twist; both endcaps solid, cyclic outward orientation retained'}

def topology(faces):
    r=queries.topology(faces);r['passed']=bool(r['bad_oriented_edges']==0 and r['components']==1 and r['euler']==2 and r['signed_wall_volume_artist_m3']>0)
    r['scope']='Connected closed orientable genus-zero solid rope shell, two caps, no lumen. Concave overall coil not a convex solid.'
    return r

def gap_rays(faces):
    rows=[]
    for x,y in itertools.product((-.02,-.01,0,.01,.02),repeat=2):
        hits=queries.segment_hits(faces,[x,y,-.005],[x,y,.02]);rows.append({'kind':'center','xy':[x,y],'passed':len(hits)==0})
    for i in range(0,145,4):
        theta=2*np.pi*i/96;r=.04+.024*theta/(2*np.pi)+.012;x,y=r*np.cos(theta),r*np.sin(theta)
        hits=queries.segment_hits(faces,[x,y,-.005],[x,y,.02]);rows.append({'kind':'interturn','step':i,'xy':[float(x),float(y)],'passed':len(hits)==0})
    return rows

def end_rays(faces):
    _,_,c,t=nominal();rows=[]
    for i in (0,240):
        outward=-t[i] if i==0 else t[i]
        for dz in (0,.001,-.001):
            point=c[i]+[0,0,dz];hits=queries.segment_hits(faces,point+outward*.004,point-outward*.001)
            good=np.any(abs(hits-.8)*.005<EPS)
            rows.append({'end_ring':i,'z_offset':dz,'passed':bool(good),'fraction_hits':hits.tolist(),'expected_fraction':.8})
    return rows

def datum(faces):
    v=nominal()[0];pts=np.unique(faces.reshape(-1,3),axis=0);rows=[]
    for i in range(0,241,8):
        p=v[i*12+9];actual=pts[np.argmin(np.sum((pts-p)**2,axis=1))];hits=g.heights(faces,float(actual[0]),float(actual[1]))
        good=np.linalg.norm(actual-p)<EPS and abs(actual[2])<EPS and len(hits)>0 and abs(float(min(hits)))<EPS
        rows.append({'ring':i,'nominal':p.tolist(),'actual':actual.tolist(),'passed':bool(good)})
    low=faces.min(axis=(0,1));high=faces.max(axis=(0,1));expected_low=v.min(axis=0);expected_high=v.max(axis=0)
    return {'passed':bool(all(r['passed'] for r in rows) and np.allclose(low,expected_low,atol=EPS,rtol=0) and np.allclose(high,expected_high,atol=EPS,rtol=0)),'points':rows,'min':low.tolist(),'max':high.tolist(),'dimensions':(high-low).tolist(),'expected_dimensions':(expected_high-expected_low).tolist(),'scope':'31 nominal underside ridge points at Z0, not continuous flat support or physical stability/load proof.'}

def inspect(nodes):
    if len(nodes)!=1 or nodes[0][0]!='solid_twisted_rope':return {'passed':False,'errors':['Expected one named solid_twisted_rope mesh']}
    f=nodes[0][1];errors=[];match=nominal_match(f);shell=topology(f);support=datum(f);gaps=gap_rays(f);ends=end_rays(f)
    if not match['passed']:errors.append('Independent nominal surface/cap/winding differs')
    if not shell['passed']:errors.append('Solid rope topology invalid')
    if not support['passed']:errors.append('Artist datum or measured bounds differs')
    if not all(r['passed'] for r in gaps):errors.append('Center/interturn gap obstructed')
    if not all(r['passed'] for r in ends):errors.append('Solid endcap missing/holed')
    return {'passed':not errors,'errors':errors,'nominal_match':match,'topology':shell,'datum':support,'gap_rays':gaps,'end_rays':ends,'tolerance_m':EPS,'limits':['2.5-turn solid spiral, shallow geometric twist only, uniform analytical hemp-like finish; not plant identity/manufacturing proof.','Closed caps are intentional; this is not a hollow hose. Center/interturn finite ray samples and all nominal faces checked separately.','31 underside datum points do not establish physical stability, usable length/load/handling/safety certification.','No capture/lead/rope physics/crafting/gameplay/icon/Godot integration; human appearance pending.']}

def controls(nodes):
    if len(nodes)!=1:return {'passed':False,'checks':{'inventory':False}}
    f=nodes[0][1];ids=match_indices(f);checks={'removed_triangle':not topology(f[1:])['passed'],'duplicate_triangle':not topology(np.concatenate([f,f[:1]]))['passed'],'reversed_triangle':not nominal_match(np.concatenate([f[:1,::-1],f[1:]]))['passed']}
    for i in (0,240):
        mask=np.all((ids>=i*12)&(ids<(i+1)*12),axis=1);changed=f[~mask]
        checks['uncapped_end_'+str(i)]=any(not r['passed'] for r in end_rays(changed) if r['end_ring']==i)
        checks['uncapped_topology_'+str(i)]=not topology(changed)['passed']
    block=queries.box([-.01,-.01,0],[.01,.01,.014]);checks['center_blocker']=any(not r['passed'] for r in gap_rays(np.concatenate([f,block])) if r['kind']=='center')
    # First interturn sample is x=.052,y=0; make a real small cross-gap obstruction.
    block=queries.box([.050,-.002,0],[.054,.002,.014]);checks['interturn_blocker']=any(not r['passed'] for r in gap_rays(np.concatenate([f,block])) if r['kind']=='interturn');checks['blockers_removed']=all(r['passed'] for r in gap_rays(f))
    for dz in (.002,-.002):checks['datum_offset_'+str(dz)]=not datum(f+[0,0,dz])['passed']
    return {'passed':all(checks.values()),'checks':checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();print(json.dumps(r,allow_nan=False));return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
