"""Offline convex exported geometry observer. Usage: MODEL --report REPORT."""
import argparse, hashlib, importlib.util, itertools, json, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
def load(path):
    spec=importlib.util.spec_from_file_location('shower_'+path.stem,path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
pods=load(ROOT/'ferramentas/playground_stepping_pods/test_geometry.py')
clip=pods.clipper
TOL=pods.TOL
BOUNDS={'Slab':([-.7,0,-.45],[.7,.1,.45]),'Column':([-.07,.1,-.07],[.07,2.24,.07]),'Arm_L':([-.55,2.16,-.045],[-.07,2.24,.045]),'Arm_R':([.07,2.16,-.045],[.55,2.24,.045]),'Head_L':([-.585,2.10,-.105],[-.375,2.16,.105]),'Head_R':([.375,2.10,-.105],[.585,2.16,.105]),'Knob_L':([-.06,1.125,.07],[-.01,1.175,.12]),'Knob_R':([.01,1.125,.07],[.06,1.175,.12])}
# Head contact is a prescribed partial footprint, not merely any positive overlap.
# (first, second, axis, direction from first to second, full footprint or nominal partial intersection)
JOINTS=[('Slab','Column',1,1,'second'),('Column','Arm_L',0,-1,'second'),('Column','Arm_R',0,1,'second'),('Arm_L','Head_L',1,-1,'intersection'),('Arm_R','Head_R',1,-1,'intersection'),('Column','Knob_L',2,1,'second'),('Column','Knob_R',2,1,'second')]

def nominal_head_overlap(name):
    # Recipe: 32-gon radius .105 centered at +/- .48, clipped by the arm.
    center=np.array([-.48 if name.endswith('L') else .48,0.])
    ring=np.array([center+.105*np.array([np.cos(i*np.pi/16),np.sin(i*np.pi/16)]) for i in range(32)])
    lo,hi=np.array(BOUNDS['Arm_'+name[-1]])[:,[0,2]]
    rect=np.array([[lo[0],lo[1]],[hi[0],lo[1]],[hi[0],hi[1]],[lo[0],hi[1]]])
    return sum(clip.projected_overlap(np.array([center,ring[i],ring[(i+1)%32]]),rect[idx]) for i in range(32) for idx in ([0,1,2],[0,2,3]))

def box_proof(t):
    lo,hi=pods.bounds(t); v=t.reshape(-1,3)
    assert all(np.all((abs(v[:,i]-lo[i])<TOL)|(abs(v[:,i]-hi[i])<TOL)) for i in range(3)), 'non-corner box vertex'
    assert len(np.unique(np.round(v,6),axis=0))==8, 'not eight corners'
    assert len(t)==12, 'box must have 12 triangles'
    for axis in range(3):
        for plane in (lo[axis],hi[axis]):
            f=t[np.max(abs(t[:,:,axis]-plane),axis=1)<TOL]
            expected=np.prod(np.delete(hi-lo,axis))
            assert len(f)==2 and abs(sum(clip.area3(x) for x in f)-expected)<TOL, 'box face incomplete'
    return True

def cylinder_proof(t,name):
    axis=1 if name.startswith('Head') else 2
    radial=[i for i in range(3) if i!=axis]
    center=np.array([(-.48 if name.endswith('L') else .48),0.] if axis==1 else [(-.035 if name.endswith('L') else .035),1.15])
    radius=.105 if axis==1 else .025
    v=np.unique(np.round(t.reshape(-1,3),7),axis=0)
    r=np.linalg.norm(v[:,radial]-center,axis=1)
    assert np.all(abs(r-radius)<TOL), ('cylinder radius',name,float(r.min()),float(r.max()))
    assert len(v)==64, ('cylinder perimeter vertices',name,len(v))
    lo,hi=pods.bounds(t)
    assert np.all((abs(v[:,axis]-lo[axis])<TOL)|(abs(v[:,axis]-hi[axis])<TOL)), ('cylinder axial layers',name)
    for plane in (lo[axis],hi[axis]):
        layer=v[abs(v[:,axis]-plane)<TOL][:,radial]-center
        angles=np.sort(np.mod(np.arctan2(layer[:,1],layer[:,0]),2*np.pi))
        assert len(angles)==32 and np.max(abs(np.diff(np.r_[angles,angles[0]+2*np.pi])-np.pi/16))<.001, ('cylinder ring',name)
    return {'axis':axis,'center_m':center.tolist(),'radius_m':radius,'perimeter_vertices':len(v),'ring_segments':32}

def clear_segment(parts,origin,direction,length):
    return not any(1e-8 < d < length-1e-8 for t in parts.values() for d in pods.roof.ray_hits(t,np.array(origin,float),np.array(direction,float)))

def interface(parts,a,b,axis,sign,coverage):
    if a not in parts or b not in parts:return None
    A,B=parts[a],parts[b]; alo,ahi=pods.bounds(A); blo,bhi=pods.bounds(B)
    plane=(ahi if sign>0 else alo)[axis]; other=(blo if sign>0 else bhi)[axis]
    if abs(plane-other)>TOL:return None
    def faces(t,direction):
        ns=pods.normals(t)
        return t[(np.max(np.abs(t[:,:,axis]-plane),axis=1)<=TOL)&(ns[:,axis]*direction>.99999)]
    fa,fb=faces(A,sign),faces(B,-sign)
    if not len(fa) or not len(fb):return None
    keep=[i for i in range(3) if i!=axis]
    area=sum(clip.projected_overlap(x[:,keep],y[:,keep]) for x in fa for y in fb)
    expected=sum(clip.area3(x) for x in fb)
    perimeter=sum(np.linalg.norm(np.max(fb.reshape(-1,3),axis=0)[keep]-np.min(fb.reshape(-1,3),axis=0)[keep])*2 for _ in [0])
    nominal=expected if coverage=='second' else nominal_head_overlap(b)
    if area<=1e-8 or abs(area-nominal)>max(1e-10,perimeter*TOL):return None
    return {'a':a,'b':b,'axis':axis,'gap_m':float(abs(plane-other)),'intersection_area_m2':float(area),'second_face_area_m2':float(expected),'required_area_m2':float(nominal),'policy':coverage}

def verify(parts):
    assert set(parts)==set(BOUNDS), ('node names',sorted(parts))
    dims={}
    for n,t in parts.items():
        lo,hi=pods.bounds(t); expected=np.array(BOUNDS[n]); actual=np.array([lo,hi]);
        assert np.max(abs(actual-expected))<TOL, ('bounds',n,actual.tolist(),expected.tolist())
        dims[n]={'min':lo.tolist(),'max':hi.tolist()}
    shapes={n:pods.shape(t) for n,t in parts.items()}
    boxes={n:box_proof(parts[n]) for n in ('Slab','Column','Arm_L','Arm_R')}
    cylinders={n:cylinder_proof(parts[n],n) for n in ('Head_L','Head_R','Knob_L','Knob_R')}
    assert abs(pods.bounds(parts['Slab'])[0][1])<=TOL, 'ground datum'
    contacts=[]; controls=[]
    for a,b,axis,sign,policy in JOINTS:
        c=interface(parts,a,b,axis,sign,policy); assert c,('missing interface',a,b); contacts.append(c)
        for label,dist in [('gap',.03),('penetration',-.03)]:
            delta=np.zeros(3);delta[axis]=sign*dist; m=dict(parts);m[b]=parts[b]+delta
            assert interface(m,a,b,axis,sign,policy) is None, (a,b,label); controls.append(a+'/'+b+':'+label)
        for n in (a,b):
            m=dict(parts);del m[n];assert interface(m,a,b,axis,sign,policy) is None;controls.append(a+'/'+b+':removed_'+n)
        delta=np.zeros(3);delta[(axis+1)%3]=3;m=dict(parts);m[b]=parts[b]+delta
        assert interface(m,a,b,axis,sign,policy) is None;controls.append(a+'/'+b+':lateral_separation')
        if policy=='intersection':
            m=dict(parts);m[b]=parts[b]+np.array([0,0,.08])
            plane=pods.bounds(parts[a])[0][1]; keep=[0,2]
            fa=parts[a][np.max(abs(parts[a][:,:,1]-plane),axis=1)<TOL]
            fb=m[b][np.max(abs(m[b][:,:,1]-plane),axis=1)<TOL]
            overlap=sum(clip.projected_overlap(x[:,keep],y[:,keep]) for x in fa for y in fb)
            assert overlap>1e-8 and overlap<nominal_head_overlap(b)-TOL*TOL, ('not a partial mutation',overlap)
            assert interface(m,a,b,axis,sign,policy) is None
            controls.append(a+'/'+b+':positive_but_insufficient_overlap')
    pairs=[]
    for a,b in itertools.combinations(sorted(parts),2):
        depth=pods.sat(shapes[a],shapes[b]);assert depth<=TOL,('interpenetration',a,b,depth)
        bad=clip.same_facing_overlap(parts[a],parts[b]);assert not bad,('same-facing overlap',a,b,bad[:2])
        pairs.append({'a':a,'b':b,'sat_min_overlap_m':depth})
    for n in ('Slab','Head_L','Knob_L'):
        assert pods.sat(shapes[n],shapes[n])>TOL;assert clip.same_facing_overlap(parts[n],parts[n]);controls.append(n+':duplicate')
        shifted=parts[n]+np.array([.005,0,0]);assert pods.sat(shapes[n],pods.shape(shifted))>TOL;assert clip.same_facing_overlap(parts[n],shifted);controls.append(n+':partial_overlap')
        assert pods.sat(shapes[n],pods.shape(parts[n]+np.array([10,0,0]))) < -TOL;controls.append(n+':separated')
    lifted={n:t+np.array([0,.03,0]) for n,t in parts.items()};assert abs(pods.bounds(lifted['Slab'])[0][1])>TOL;controls.append('assembly_lifted')
    clearances={}
    for a,b in [('Knob_L','Knob_R'),('Head_L','Head_R')]:
        x=pods.sat(shapes[a],shapes[b]);assert x < -TOL;clearances[a+'/'+b]=float(-x)
    rays=[]
    for name in ('Head_L','Head_R','Knob_L','Knob_R'):
        x= (-1 if name.endswith('L') else 1)*(.48 if name.startswith('Head') else .035)
        if name.startswith('Head'):
            origin=np.array([x,2.09,0.]); direction=np.array([0.,-1.,0.]); u=np.array([.02,0,0]);v=np.array([0,0,.02])
        else:
            origin=np.array([x,1.15,.13]);direction=np.array([0.,0.,1.]);u=np.array([.01,0,0]);v=np.array([0,.01,0])
        length=.2; mid=origin+direction*length/2
        blocker=np.array([[mid-u-v,mid+u-v,mid+v*2]])
        assert clear_segment(parts,origin,direction,length), ('blocked clearance',name)
        modified=dict(parts);modified['synthetic_blocker']=blocker
        assert not clear_segment(modified,origin,direction,length), ('blocker not detected',name)
        controls.append(name+':clearance_blocker')
        rays.append({'piece':name,'origin_m':origin.tolist(),'direction':direction.tolist(),'length_m':length})
    return {'dimensions_m':dims,'box_proofs':boxes,'cylinders':cylinders,'finite_clearance_rays':rays,'interfaces':contacts,'pairs':pairs,'clearances_lower_bound_m':clearances,'negative_controls':controls,'tolerance_m':TOL}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',required=True,type=Path);args=p.parse_args()
    result={'passed':False,'model':str(args.model),'script_sha256':sha(Path(__file__))}
    try:
        result['model_sha256']=sha(args.model); result['sha256']=result['model_sha256']
        deps=['ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py'];result['dependency_hashes']={n:sha(ROOT/n) for n in deps}
        audit=pods.road.RoadAudit(args.model);resources=audit.run();assert not resources['errors'],resources['errors']
        parts,normals=pods.extract(audit);result.update(verify(parts));result['normal_min_dot']=normals;result['resource_warnings']=resources['warnings'];result['passed']=True
        result['limitations']=['Float SAT for convex closed meshes with direction rounding, not exact arithmetic or within-component self-intersection proof.','Triangle clipping measures nominal recipe-derived partial head/arm overlap, not full head coverage; clipper ignores tiny projected overlap.','World normals are compared per corner with winding using inverse-transpose transforms; positive dot is required, not exact alignment.','Heads are solid cosmetic 32-sided cylinders: no nozzle holes, fluid passage or hydraulic function is demonstrated.','Four finite clearance rays sample only the reported segments; they do not establish clearance volumes.','Clearances are separating-axis lower bounds, not exact Euclidean distances.','No engine, visual, hydraulic, accessibility, structural or safety certification.']
    except Exception as e:result['error']=repr(e)
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8');print(('PASS' if result['passed'] else 'FAIL'),args.report,result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
