"""Nine narrow extracted-fiber strips, not a selected plant or manufactured rope."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
EPS=1e-5

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('fiber_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
shared=load('fiber_queries',ROOT/'ferramentas/transfer_hose_prop/check_geometry.py')
NAMES=[f'fiber_{i+1:02d}' for i in range(9)]

def nominal(name):
    i=NAMES.index(name);t=np.arange(9)/8;length=.150-.006*(i%3);offset=.003*((i%3)-1)
    centers=np.column_stack((offset+(t-.5)*length,.0045*(i-4)+.00065*np.sin(np.pi*(t+.15*i)),np.full(9,.0006)))
    taper=np.array([.35,.75,1,1,1,1,1,.75,.35]);phi=np.arange(8)*2*np.pi/8
    delta=np.zeros((9,8,3));delta[:,:,1]=.0015*taper[:,None]*np.cos(phi);delta[:,:,2]=.0006*taper[:,None]*np.sin(phi)
    vertices=(centers[:,None,:]+delta).reshape(-1,3);faces=[]
    for section in range(8):
        for side in range(8):
            a=section*8+side;b=section*8+(side+1)%8;c=b+8;d=a+8
            faces.extend(((a,b,c),(a,c,d)))
    for side in range(1,7):faces.extend(((0,side+1,side),(64,64+side,64+side+1)))
    return vertices,np.asarray(faces),centers

def shape(name,faces):
    v,expected,_=nominal(name);pts=faces.reshape(-1,3);dist=np.linalg.norm(pts[:,None,:]-v[None,:,:],axis=2);ids=np.argmin(dist,axis=1).reshape(-1,3);error=np.linalg.norm(faces-v[ids],axis=2)
    required=Counter(map(shared.oriented_key,expected));actual=Counter(map(shared.oriented_key,ids));missing=required-actual;extra=actual-required
    topology=shared.topology(faces);topology['passed']=bool(topology['bad_oriented_edges']==0 and topology['components']==1 and topology['euler']==2 and topology['signed_wall_volume_artist_m3']>0)
    topology['scope']='Closed solid strip shell, genus-zero, outward nominal surfaces; no hollow lumen.'
    ok=not missing and not extra and np.all(error<EPS) and len(set(ids.reshape(-1)))==72 and topology['passed']
    return {'node':name,'passed':bool(ok),'nominal_vertices':72,'nominal_triangles':140,'mapped_vertices':len(set(ids.reshape(-1).tolist())),'missing_oriented_triangles':sum(missing.values()),'extra_oriented_triangles':sum(extra.values()),'maximum_position_error_m':float(error.max()),'topology':topology}

def datum(nodes):
    rows=[]
    for name,f in nodes:
        v=nominal(name)[0];points=np.unique(f.reshape(-1,3),axis=0)
        for section in range(2,7):
            target=v[section*8+6];p=points[np.argmin(np.sum((points-target)**2,axis=1))];hits=g.heights(f,float(p[0]),float(p[1]));z=float(min(hits)) if len(hits) else None
            rows.append({'node':name,'section':section,'nominal':target.tolist(),'actual':p.tolist(),'z':z,'passed':bool(np.linalg.norm(p-target)<EPS and z is not None and abs(z)<EPS)})
    return rows

def separation(nodes):
    rows=[]
    for (a,f),(b,other) in itertools.combinations(nodes,2):
        delta=np.maximum(f.min(axis=(0,1))-other.max(axis=(0,1)),other.min(axis=(0,1))-f.max(axis=(0,1)))
        rows.append({'pieces':[a,b],'axis_gaps_m':delta.tolist(),'passed':bool(np.any(delta>EPS))})
    return rows

def end_rays(nodes):
    rows=[]
    for name,f in nodes:
        centers=nominal(name)[2]
        for section,sign in ((0,-1),(8,1)):
            c=centers[section];start=c+[sign*.001,0,0];end=c-[sign*.001,0,0];hits=shared.segment_hits(f,start,end)
            rows.append({'node':name,'end':section,'passed':bool(np.any(abs(hits-.5)*.002<EPS))})
    return rows

def inspect(nodes):
    by=dict(nodes);errors=[]
    if len(nodes)!=9 or set(by)!=set(NAMES):return {'passed':False,'errors':['Expected nine exact fiber strips'], 'strands':[],'datum':[]}
    strands=[shape(n,f) for n,f in nodes]
    if not all(r['passed'] for r in strands):errors.append('Independent nominal tapered wave or oriented strip topology differs')
    ground=datum(nodes);separate=separation(nodes);ends=end_rays(nodes)
    if not all(r['passed'] for r in ground):errors.append('Middle underside datum differs')
    if not all(r['passed'] for r in separate):errors.append('Strips overlap/touch; expected separated pieces')
    if not all(r['passed'] for r in ends):errors.append('Solid tapered end cap missing')
    allf=np.concatenate([f for _,f in nodes]);span=allf.max(axis=(0,1))-allf.min(axis=(0,1));v=np.concatenate([nominal(n)[0] for n in NAMES]);expected=v.max(axis=0)-v.min(axis=0)
    if not np.allclose(span,expected,atol=EPS,rtol=0):errors.append('Artist envelope differs')
    return {'passed':not errors,'errors':errors,'strands':strands,'datum':ground,'separation':separate,'end_rays':ends,'dimensions':span.tolist(),'expected_dimensions':expected.tolist(),'tolerance_m':EPS,'limitations':['One extracted-fiber visual resource group, nine loose stylized strands, not inventory quantity/recipe yield.','All nominal oriented triangles checked; AABB separation excludes intersections between distinct strips, never claims convexity of wavy strips.','Five middle underside ridge points per strip at datum, tapered ends slightly lifted intentionally; no physical stability/strength/manufacturing/safety certification.','No source plant/species selected; harvestable plant/icon/loot/crafting/Godot/gameplay/integration/human appearance pending.']}

def controls(nodes):
    by=dict(nodes);rows=[]
    if len(nodes)!=9 or set(by)!=set(NAMES):return {'passed':False,'strands':[]}
    for name,f in nodes:
        v=nominal(name)[0];r={'node':name}
        r['removed_triangle']=not shape(name,f[1:])['passed'];r['duplicate_triangle']=not shape(name,np.concatenate([f,f[:1]]))['passed']
        changed=f.copy();changed[0]=changed[0,::-1];r['reversed_triangle']=not shape(name,changed)['passed']
        r['raised']=not all(d['passed'] for d in datum([(name,f+[0,0,.0002])]))
        r['buried']=not all(d['passed'] for d in datum([(name,f-[0,0,.0002])]))
        for end in (0,8):
            plane=v[end*8,0];mask=np.all(abs(f[:,:,0]-plane)<EPS,axis=1);changed=f[~mask]
            r['uncapped_'+str(end)]=any(not d['passed'] for d in end_rays([(name,changed)]) if d['end']==end)
        rows.append(r)
    duplicate=separation(nodes+[('duplicated_strip',by[NAMES[0]].copy())]);global_checks={'duplicate_overlap_rejected':any(not r['passed'] for r in duplicate),'missing_strip':not inspect(nodes[1:])['passed']}
    keys=('removed_triangle','duplicate_triangle','reversed_triangle','raised','buried','uncapped_0','uncapped_8')
    return {'passed':bool(all(all(r[k] for k in keys) for r in rows) and all(global_checks.values())),'strands':rows,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();print(json.dumps(r,allow_nan=False));return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
