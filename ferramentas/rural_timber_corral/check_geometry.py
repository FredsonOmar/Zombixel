"""Explicit transformed 21-piece corral: all rail ends, six ground posts and open bays."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('corral_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('corral_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('corral_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
POSTS={name:(x,y) for name,x,y in [('rear_left',-1.93,1.43),('rear_right',1.93,1.43),('front_left',-1.93,-1.43),('front_right',1.93,-1.43),('entry_left',-.77,-1.43),('entry_right',.77,-1.43)]}

def names():
    return {'post_'+p for p in POSTS}|{f'{bay}_rail_{i}' for bay in ('rear','side_left','side_right','front_left','front_right') for i in (1,2,3)}

def relations():
    rows=[]
    for i in (1,2,3):
        rows.extend(((f'rear_rail_{i}','post_rear_left',0,-1),(f'rear_rail_{i}','post_rear_right',0,1)))
        for side in ('left','right'):
            rows.extend(((f'side_{side}_rail_{i}',f'post_front_{side}',1,-1),(f'side_{side}_rail_{i}',f'post_rear_{side}',1,1)))
        rows.extend(((f'front_left_rail_{i}','post_front_left',0,-1),(f'front_left_rail_{i}','post_entry_left',0,1),(f'front_right_rail_{i}','post_entry_right',0,-1),(f'front_right_rail_{i}','post_front_right',0,1)))
    return rows

def interface(a,b,axis,sign,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat)
    target=.10*.065;tol=2*(.10+.065)*EPS
    p['nominal_area_m2']=target
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def axis_hits(faces,axis,a,b):
    remaining=[i for i in range(3) if i!=axis]
    return g.heights(faces[:,:,[*remaining,axis]],a,b)

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper()
    if len(nodes)!=21 or set(by)!=names():return {'passed':False,'errors':['Expected exact six-post/fifteen-rail inventory'],'interfaces':[]}
    shells=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-9:errors.append('Invalid closed oriented box '+name)
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign in relations():
        p=interface(a,b,axis,sign,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete rail terminal '+a+' -> '+b)
    ground=[]
    for name,(x,y) in POSTS.items():
        f=by['post_'+name];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
        if np.any(abs(lo-[x-.07,y-.07,0])>EPS) or np.any(abs(hi-[x+.07,y+.07,1.45])>EPS):errors.append('Nominal post bounds changed '+name)
        # Query the actual FLOAT-exported corners after independent nominal-bound
        # comparison; ideal decimal coordinates can lie nanometres outside them.
        for sx,sy in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
            hits=g.heights(f,float(sx),float(sy));z=float(min(hits)) if len(hits) else None
            ground.append({'post':name,'z':z})
            if z is None or abs(z)>EPS:errors.append('Post not flat grounded '+name)
    faces=np.concatenate([f for _,f in nodes]);entrance=[]
    for x,z in itertools.product((-.6,-.3,0.,.3,.6),(.15,.4,.8,1.2,1.4)):
        hits=axis_hits(faces,1,x,z);passed=not any(-1.7<y<-1.2 for y in hits)
        entrance.append({'x':x,'z':z,'passed':passed})
        if not passed:errors.append('Front entrance blocked')
    interior=[]
    for x,y in itertools.product(np.linspace(-1.6,1.6,5),np.linspace(-1.1,1.1,5)):
        hits=g.heights(faces,float(x),float(y));passed=not any(-.1<z<1.7 for z in hits)
        interior.append({'x':float(x),'y':float(y),'passed':passed})
        if not passed:errors.append('Open top/interior has filler')
    gaps=[];positive=[]
    for axis,a,center,label in [(1,x,1.43,'rear') for x in (-1.,0.,1.)]+[(1,x,-1.43,'front') for x in (-1.3,1.3)]+[(0,y,x,'side') for y in (-1.,0.,1.) for x in (-1.93,1.93)]:
        for z in (.2,.6,1.0,1.35):
            hits=axis_hits(faces,axis,a,z);passed=not any(abs(v-center)<.10 for v in hits)
            gaps.append({'bay':label,'horizontal':a,'z':z,'passed':passed})
            if not passed:errors.append('Rail bay gap blocked')
        for z in (.4,.8,1.2):
            hits=axis_hits(faces,axis,a,z);passed=any(abs(v-center)<.05 for v in hits)
            positive.append({'bay':label,'horizontal':a,'z':z,'passed':passed})
            if not passed:errors.append('Declared rail missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'ground':ground,'entrance_rays':entrance,'interior_rays':interior,'gap_rays':gaps,'positive_rail_rays':positive,'pairwise':pairs,'tolerance_m':EPS,'limitations':['Open empty six-post pen, fixed nominal rail terminals and post footprints, not livestock containment/safety/load engineering.','Finite rays against complete exported assembly, no collision/navigation/engine/aesthetic acceptance.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    for a,b,axis,sign in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=5
        row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    globals={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_entry_post':not inspect([(n,f) for n,f in nodes if n!='post_entry_left'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(globals.values()),'interfaces':mut,'global':globals}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
