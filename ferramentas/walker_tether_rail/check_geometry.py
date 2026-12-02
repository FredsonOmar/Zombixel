"""Transformed exact twelve-box tether prop, all supports and an actually open metal loop."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('tether_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('tether_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('tether_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5

def nominal():
    boxes={}
    for side,x in [('l',-.9),('r',.9)]:
        boxes['footing_'+side]=([x-.19,-.19,0],[x+.19,.19,.12])
        boxes['post_'+side]=([x-.1,-.1,.12],[x+.1,.1,1.55])
    for i,z in enumerate((.45,.85,1.25),1):boxes[f'rail_{i}']=([-.8,-.045,z],[.8,.045,z+.1])
    for i,z in enumerate((.78,.94),1):
        boxes[f'mount_pad_{i}']=([-.96,-.12,z-.04],[-.84,-.10,z+.04])
        boxes[f'standoff_{i}']=([-.92,-.23,z-.02],[-.88,-.12,z+.02])
    boxes['outer_bar']=([-.92,-.27,.76],[-.88,-.23,.96])
    return boxes

def relations():
    rows=[(f'post_{s}',f'footing_{s}',2,-1,.2*.2) for s in ('l','r')]
    for i in (1,2,3):rows.extend([(f'rail_{i}','post_l',0,-1,.09*.1),(f'rail_{i}','post_r',0,1,.09*.1)])
    for i in (1,2):rows.extend([(f'mount_pad_{i}','post_l',1,1,.12*.08),(f'standoff_{i}',f'mount_pad_{i}',1,1,.04*.04),(f'standoff_{i}','outer_bar',1,-1,.04*.04)])
    return rows

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target
    tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def axis_hits(faces,axis,a,b):
    remaining=[i for i in range(3) if i!=axis]
    return g.heights(faces[:,:,[*remaining,axis]],a,b)

def clear_loop(faces):
    rows=[]
    for y,z in itertools.product((-.21,-.18,-.14),(.82,.86,.90)):
        hits=axis_hits(faces,0,y,z);good=not any(-1.1<x<-.7 for x in hits);rows.append({'y':y,'z':z,'passed':bool(good)})
    return rows

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=12 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact two-footing/two-post/three-rail/five-loop-parts inventory'],'interfaces':[]}
    shells=[];bounds=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-10:errors.append('Invalid closed oriented box '+name)
        lo,hi=expected[name];p=np.unique(f.reshape(-1,3),axis=0);corners=np.array(list(itertools.product(*zip(lo,hi))))
        good=len(p)==8 and np.all(np.min(np.linalg.norm(corners[:,None,:]-p[None,:,:],axis=2),axis=1)<EPS) and len(f)==12
        bounds.append({'node':name,'passed':bool(good),'nominal_min':lo,'nominal_max':hi})
        if not good:errors.append('Nominal complete-box geometry differs '+name)
    pairwise=sat.inspect(nodes)
    if not pairwise['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        p=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete supported face '+a+' -> '+b)
    ground=[]
    for side in ('l','r'):
        f=by['footing_'+side];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
        for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
            hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;ground.append({'footing':side,'z':z})
            if z is None or abs(z)>EPS:errors.append('Footing not flat on ground')
    faces=np.concatenate([f for _,f in nodes]);opening=clear_loop(faces)
    if not all(row['passed'] for row in opening):errors.append('Tie loop aperture blocked')
    gaps=[];positive=[]
    for x in (-.6,-.3,0.,.3,.6):
        for z in (.25,.65,1.10,1.45):
            good=not any(-.2<y<.2 for y in axis_hits(faces,1,x,z));gaps.append({'x':x,'z':z,'passed':bool(good)})
            if not good:errors.append('Fence rail gap blocked')
        for z in (.50,.90,1.30):
            good=any(abs(y)<.05 for y in axis_hits(faces,1,x,z));positive.append({'x':x,'z':z,'passed':bool(good)})
            if not good:errors.append('Required timber rail missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':bounds,'interfaces':interfaces,'ground':ground,'loop_rays':opening,'gap_rays':gaps,'positive_rail_rays':positive,'pairwise':pairwise,'tolerance_m':EPS,'limitations':['Original static visual tether point only; no rope, walker, interaction or gameplay.','Nine finite cross-aperture rays and twenty rail-gap rays, not collision/safety/load certification.','Full nominal interface footprints with two separate contacts to outer tie bar; no global connectivity substituted for either required terminal.']}

def box(lo,hi):
    v=np.array(list(itertools.product(*zip(lo,hi))));idx=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
    return v[idx]

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=2;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    faces=np.concatenate([f for _,f in nodes]);cap=box([-.92,-.23,.80],[-.88,-.12,.92]);blocked=clear_loop(np.concatenate([faces,cap]));duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['outer_bar'].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_post':not inspect([(n,f) for n,f in nodes if n!='post_l'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'loop_cap_rejected':all(not row['passed'] for row in blocked),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
