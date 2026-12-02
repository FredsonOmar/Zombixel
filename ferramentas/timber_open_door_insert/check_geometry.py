"""Open180 timber door: nominal contacts, clear doorway volume and open U grip."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('open_door_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('open_door_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('open_door_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5

def nominal():
    return {'jamb_left':([-.60,-.06,0],[-.45,.06,2.12]),'jamb_right':([.45,-.06,0],[.60,.06,2.12]),'header':([-.60,-.06,2.12],[.60,.06,2.24]),'leaf':([-1.53,-.18,.03],[-.51,-.14,2.10]),'panel_lower':([-1.41,-.14,.22],[-.63,-.12,.88]),'panel_upper':([-1.41,-.14,1.18],[-.63,-.12,1.96]),'pad_lower':([-1.50,-.14,.98],[-1.44,-.12,1.04]),'pad_upper':([-1.50,-.14,1.12],[-1.44,-.12,1.18]),'standoff_lower':([-1.485,-.12,.995],[-1.455,-.06,1.025]),'standoff_upper':([-1.485,-.12,1.135],[-1.455,-.06,1.165]),'grip_bar':([-1.485,-.06,.995],[-1.455,-.03,1.165]),'mount_lower':([-.60,-.14,.45],[-.51,-.06,.57]),'mount_upper':([-.60,-.14,1.45],[-.51,-.06,1.57])}

def relations():
    rows=[('jamb_'+s,'header',2,1,.15*.12) for s in ('left','right')]
    rows += [('panel_lower','leaf',1,-1,.78*.66),('panel_upper','leaf',1,-1,.78*.78)]
    for s in ('lower','upper'):
        rows += [('pad_'+s,'leaf',1,-1,.06*.06),('standoff_'+s,'pad_'+s,1,-1,.03*.03),('standoff_'+s,'grip_bar',1,1,.03*.03),('mount_'+s,'jamb_left',1,1,.09*.12),('mount_'+s,'leaf',1,-1,.09*.12)]
    return rows

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def box(lo,hi):
    v=np.array(list(itertools.product(*zip(lo,hi))));idx=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
    return v[idx]

def aperture_volume(nodes,sat):
    lo=[-.45,-.24,0];hi=[.45,.12,2.12];probe=box(lo,hi)
    blockers=[name for name,f in nodes if sat.positive_volume(probe,f)]
    return {'passed':not blockers,'blockers':blockers,'min':lo,'max':hi,'tolerance_m':EPS,'scope':'Actual convex-piece intersection with full declared door-aperture prism; not pedestrian clearance/collision/installation certification'}

def aperture_rays(faces):
    rows=[]
    for x,z in itertools.product((-.36,-.18,0,.18,.36),(.13,.55,1.05,1.55,2.04)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=not any(-.24-EPS<=y<=.12+EPS for y in hits);rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def grip_rays(faces):
    rows=[]
    for y,z in itertools.product((-.11,-.09,-.07),(1.04,1.08,1.12)):
        hits=g.heights(faces[:,:,[1,2,0]],y,z);good=not any(-1.51<x<-1.43 for x in hits);rows.append({'y':y,'z':z,'passed':bool(good)})
    return rows

def leaf_rays(faces):
    rows=[]
    for x,z in itertools.product((-1.40,-1.22,-1.02,-.82,-.64),(.13,.55,1.05,1.55,2.04)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=any(abs(y+.18)<=EPS for y in hits) and any(abs(y+.14)<=EPS for y in hits);rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=13 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact three-frame/leaf/two-panels/five-grip/two-mount inventory'],'interfaces':[]}
    shells=[];boxes=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-10:errors.append('Invalid closed oriented box '+name)
        lo,hi=expected[name];p=np.unique(f.reshape(-1,3),axis=0);corners=np.array(list(itertools.product(*zip(lo,hi))))
        good=len(p)==8 and np.all(np.min(np.linalg.norm(corners[:,None,:]-p[None,:,:],axis=2),axis=1)<EPS) and len(f)==12
        boxes.append({'node':name,'passed':bool(good),'nominal_min':lo,'nominal_max':hi})
        if not good:errors.append('Nominal complete-box geometry differs '+name)
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        p=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete supported face '+a+' -> '+b)
    datum=[]
    for name in ('jamb_left','jamb_right'):
        f=by[name];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
        for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
            hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;datum.append({'piece':name,'z':z})
            if z is None or abs(z)>EPS:errors.append('Wrong authoring datum')
    faces=np.concatenate([f for _,f in nodes]);grip=grip_rays(faces);leaves=leaf_rays(faces);opening=aperture_rays(faces);volume=aperture_volume(nodes,sat)
    if not all(r['passed'] for r in grip):errors.append('Grip aperture blocked')
    if not all(r['passed'] for r in leaves):errors.append('Open side-leaf face missing')
    if not volume['passed'] or not all(r['passed'] for r in opening):errors.append('Declared door aperture blocked')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':boxes,'interfaces':interfaces,'datum':datum,'grip_rays':grip,'leaf_rays':leaves,'aperture_rays':opening,'aperture_volume':volume,'pairwise':pairs,'tolerance_m':EPS,'limitations':['One static open180 door visual state, not a verified mechanism or motion path.','Two rectangular mounting blocks with both frame and leaf contacts required, not engineered hinge hardware.','Raised panels and both grip terminals checked separately; grip openness is finite ray evidence.','Whole declared aperture prism checked against convex exported pieces; not pedestrian clearance, collision, installation, safety, load or engineering certification.','Authoring datum only; human aesthetic approval and Godot/integration pending.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=4;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    faces=np.concatenate([f for _,f in nodes]);cap=box([-1.485,-.12,1.025],[-1.455,-.06,1.135]);duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['leaf'].copy())]);block=('aperture_blocker',box([-.40,-.12,.20],[.40,-.08,2.0]));small=('off_ray_blocker',box([.07,-.12,.35],[.09,-.08,.37]))
    checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_jamb':not inspect([(n,f) for n,f in nodes if n!='jamb_left'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'grip_cap':all(not r['passed'] for r in grip_rays(np.concatenate([faces,cap]))),'leaf_removed':any(not r['passed'] for r in leaf_rays(np.concatenate([f for n,f in nodes if n!='leaf']))),'aperture_blocker':not aperture_volume(nodes+[block],sat)['passed'] and any(not r['passed'] for r in aperture_rays(np.concatenate([f for _,f in nodes+[block]]))),'off_ray_blocker':not aperture_volume(nodes+[small],sat)['passed'] and all(r['passed'] for r in aperture_rays(np.concatenate([f for _,f in nodes+[small]]))),'blocker_removed':aperture_volume(nodes,sat)['passed'],'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(checks.values()),'interfaces':mut,'global':checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
