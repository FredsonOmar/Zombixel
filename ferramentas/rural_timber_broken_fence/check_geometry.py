"""Exported damaged bay: four nominal oblique closed stubs, contacts and actual gaps."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('broken_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('broken_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('broken_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
POSTS={'left':-1.,'right':1.}
FRACTURES={'middle_left':(.75,-.26,-.20),'middle_right':(.75,.28,.22),'upper_left':(1.15,-.43,-.36),'upper_right':(1.15,.38,.45)}

def nominal():
    vertices={}
    for name,x in POSTS.items():
        vertices['footing_'+name]=np.array(list(itertools.product((x-.17,x+.17),(-.17,.17),(0,.10))))
        vertices['post_'+name]=np.array(list(itertools.product((x-.08,x+.08),(-.08,.08),(.10,1.45))))
    vertices['bottom_rail']=np.array(list(itertools.product((-.92,.92),(-.0325,.0325),(.35,.45))))
    for name,(z,bottom,top) in FRACTURES.items():
        end=-.92 if name.endswith('left') else .92
        vertices[name]=np.array([(x,y,h) for y in (-.0325,.0325) for h,cut in ((z,bottom),(z+.10,top)) for x in (end,cut)])
    return vertices

def relations():
    rows=[('post_'+s,'footing_'+s,2,-1,.16*.16) for s in POSTS]
    rows.extend([('bottom_rail','post_left',0,-1,.065*.10),('bottom_rail','post_right',0,1,.065*.10)])
    for name in FRACTURES:
        side='left' if name.endswith('left') else 'right';rows.append((name,'post_'+side,0,-1 if side=='left' else 1,.065*.10))
    return rows

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def bay_rays(faces):
    gap_points=[(x,z) for x in (-.7,-.35,0,.35,.7) for z in (.2,.6,1.0,1.38)]
    gap_points += [(x,z) for x in (-.15,0,.15) for z in (.775,.825,1.175,1.225)]
    positive_points=[(x,.4) for x in (-.7,-.35,0,.35,.7)]+[(x,z) for x in (-.7,.7) for z in (.8,1.2)]
    def sample(points,expected):
        rows=[]
        for x,z in points:
            hits=g.heights(faces[:,:,[0,2,1]],x,z);present=any(abs(v)<.04 for v in hits);rows.append({'x':x,'z':z,'passed':bool(present==expected)})
        return rows
    return sample(gap_points,False),sample(positive_points,True)

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=9 or set(by)!=set(expected):return {'passed':False,'errors':['Expected two-founded-post/intact bottom/four fractured stubs inventory'],'interfaces':[]}
    shells=[];shapes=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-10:errors.append('Invalid closed oriented prism '+name)
        p=np.unique(f.reshape(-1,3),axis=0);v=expected[name];good=len(p)==8 and np.all(np.min(np.linalg.norm(v[:,None,:]-p[None,:,:],axis=2),axis=1)<EPS) and len(f)==12
        shapes.append({'node':name,'passed':bool(good),'nominal_vertices':v.tolist(),'kind':'convex oblique-ended prism' if name in FRACTURES else 'axis-aligned box'})
        if not good:errors.append('Nominal complete-prism geometry differs '+name)
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        p=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete supported face '+a+' -> '+b)
    ground=[]
    for name in POSTS:
        f=by['footing_'+name];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
        for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
            hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;ground.append({'footing':name,'z':z})
            if z is None or abs(z)>EPS:errors.append('Footing not flat on ground')
    gaps,positive=bay_rays(np.concatenate([f for _,f in nodes]))
    if not all(row['passed'] for row in gaps):errors.append('Required rail or fracture gap blocked')
    if not all(row['passed'] for row in positive):errors.append('Declared rail or attached stub missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'shapes':shapes,'interfaces':interfaces,'ground':ground,'gap_rays':gaps,'positive_rail_rays':positive,'fracture_endpoints':{name:{'z_bottom':z,'x_bottom':b,'x_top':t,'passed':next(row['passed'] for row in shapes if row['node']==name)} for name,(z,b,t) in FRACTURES.items()},'pairwise':pairs,'tolerance_m':EPS,'limitations':['One static broken visual state, not damage animation/destruction/physics/collision/gameplay.','Four retained stubs intentionally cantilever from complete attached terminal faces; no support across absent central sections or load/engineering/safety claims.','Oblique ends use existing timber material, not authored fresh cross-section grain or splinter detail.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=3;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['middle_left'].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_post':not inspect([(n,f) for n,f in nodes if n!='post_left'])['passed'],'duplicate_prism':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
