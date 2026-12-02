"""Closed visual overlay door: nominal boxes, fixed mounting strips and grip aperture."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('door_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('door_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('door_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
# Reuse only the read-only polygon clipping primitive, never its window criteria.
clipper=load('door_polygon_clipping',ROOT/'ferramentas/boarded_window_insert/check_geometry.py')
EPS=1e-5

def nominal():
    return {'jamb_left':([-.60,-.06,0],[-.45,.06,2.12]),'jamb_right':([.45,-.06,0],[.60,.06,2.12]),'header':([-.60,-.06,2.12],[.60,.06,2.24]),'leaf':([-.51,-.10,.03],[.51,-.06,2.10]),'panel_lower':([-.39,-.12,.22],[.39,-.10,.88]),'panel_upper':([-.39,-.12,1.18],[.39,-.10,1.96]),'pad_lower':([.42,-.12,.98],[.48,-.10,1.04]),'pad_upper':([.42,-.12,1.12],[.48,-.10,1.18]),'standoff_lower':([.435,-.18,.995],[.465,-.12,1.025]),'standoff_upper':([.435,-.18,1.135],[.465,-.12,1.165]),'grip_bar':([.435,-.21,.995],[.465,-.18,1.165])}

def relations():
    rows=[('jamb_'+s,'header',2,1,.15*.12) for s in ('left','right')]
    rows += [('leaf','jamb_'+s,1,1,.06*2.07) for s in ('left','right')]
    rows += [('panel_lower','leaf',1,1,.78*.66),('panel_upper','leaf',1,1,.78*.78)]
    for s in ('lower','upper'):
        rows += [('pad_'+s,'leaf',1,1,.06*.06),('standoff_'+s,'pad_'+s,1,1,.03*.03),('standoff_'+s,'grip_bar',1,-1,.03*.03)]
    return rows

def strip(a,b,jamb,sat):
    x0,x1=(-.51,-.45) if jamb=='jamb_left' else (.45,.51)
    boundary=[np.array(p) for p in ((x0,.03),(x1,.03),(x1,2.10),(x0,2.10))]
    def faces(mesh,sign):
        if not len(mesh):return []
        normals=sat.data(mesh)[1]
        return [t[:,[0,2]] for t,n in zip(mesh,normals) if n[1]*sign>1-1e-6 and np.max(abs(t[:,1]+.06))<=EPS]
    aa=[clipper.clip(list(t),boundary) for t in faces(a,1)];aa=[p for p in aa if clipper.area(p)>1e-12]
    bb=[clipper.clip(list(t),boundary) for t in faces(b,-1)];bb=[p for p in bb if clipper.area(p)>1e-12]
    required=.06*2.07;tol=2*(.06+2.07)*EPS
    own=sum(clipper.area(p) for p in aa);support=sum(clipper.area(p) for p in bb);covered=sum(clipper.area(clipper.clip(p,q)) for p in aa for q in bb)
    good=all(abs(v-required)<=tol for v in (own,support,covered))
    return {'passed':bool(good),'nominal_area_m2':required,'required_area_m2':required,'leaf_patch_area_m2':own,'jamb_patch_area_m2':support,'covered_area_m2':covered,'area_tolerance_m2':tol,'nominal_patch_xz':[p.tolist() for p in boundary],'axis':1,'sign':1,'plane':-.06,'scope':'Fixed visual overlay strip, not hinged installation or full-leaf support'}

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    if a=='leaf':return strip(by[a],by[b],b,sat)
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def grip_rays(faces):
    rows=[]
    for y,z in itertools.product((-.17,-.15,-.13),(1.04,1.08,1.12)):
        hits=g.heights(faces[:,:,[1,2,0]],y,z);good=not any(.40<x<.49 for x in hits);rows.append({'y':y,'z':z,'passed':bool(good)})
    return rows

def leaf_rays(faces):
    rows=[]
    for x,z in itertools.product((-.30,-.15,0,.15,.30),(.13,.55,1.05,1.55,2.04)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=any(abs(y+.06)<=EPS for y in hits);rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def box(lo,hi):
    v=np.array(list(itertools.product(*zip(lo,hi))));idx=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
    return v[idx]

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=11 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact three-frame/leaf/two-panels/five-grip-parts inventory'],'interfaces':[]}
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
    faces=np.concatenate([f for _,f in nodes]);opening=grip_rays(faces);closed=leaf_rays(faces)
    if not all(row['passed'] for row in opening):errors.append('Grip aperture blocked')
    if not all(row['passed'] for row in closed):errors.append('Solid leaf closure missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':boxes,'interfaces':interfaces,'datum':datum,'grip_rays':opening,'leaf_rays':closed,'pairwise':pairs,'tolerance_m':EPS,'limitations':['One static overlay visual insert; no actual wall, hinges, security or working door.','Two fixed .06x2.07m overlay jamb strips, not complete leaf support or operating hinge joint.','Raised panels and grip parts have complete contacts; two bar terminal patches required separately.','Datum and finite rays are authoring checks, not installed structural/ground/load/safety/engine certification.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=4;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    faces=np.concatenate([f for _,f in nodes]);cap=box([.435,-.18,1.025],[.465,-.12,1.135]);blocked=grip_rays(np.concatenate([faces,cap]));duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['leaf'].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_jamb':not inspect([(n,f) for n,f in nodes if n!='jamb_left'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'grip_cap_rejected':all(not row['passed'] for row in blocked),'leaf_removed':any(not row['passed'] for row in leaf_rays(np.concatenate([f for n,f in nodes if n!='leaf']))),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
