"""Seven-piece insert: four frame terminals and six independent fixed board patches."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('window_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('window_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('window_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
BOARD_Z={'board_1':.30,'board_2':.75,'board_3':1.20}

def nominal():
    boxes={'jamb_left':([-.71,-.06,.12],[-.59,.06,1.60]),'jamb_right':([.59,-.06,.12],[.71,.06,1.60]),'sill':([-.71,-.06,0],[.71,.06,.12]),'lintel':([-.71,-.06,1.60],[.71,.06,1.72])}
    for name,z in BOARD_Z.items():boxes[name]=([-.71,-.10,z],[.71,-.06,z+.20])
    return boxes

def relations():
    rows=[('jamb_'+s,'sill',2,-1,.12*.12) for s in ('left','right')]+[('jamb_'+s,'lintel',2,1,.12*.12) for s in ('left','right')]
    rows += [(name,'jamb_'+side,1,1,.12*.20) for name in BOARD_Z for side in ('left','right')]
    return rows

def cross(a,b):return float(a[0]*b[1]-a[1]*b[0])
def area(poly):return abs(sum(cross(a,b) for a,b in zip(poly,poly[1:]+poly[:1])))/2 if len(poly)>2 else 0.

def clip(poly,boundary):
    poly=list(poly)
    orientation=1 if sum(cross(a,b) for a,b in zip(boundary,boundary[1:]+boundary[:1]))>0 else -1
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):
        if not poly:break
        out=[];p=poly[-1];vp=orientation*cross(b-a,p-a)
        for q in poly:
            vq=orientation*cross(b-a,q-a)
            if (vq>=-1e-12)!=(vp>=-1e-12):out.append(p+(q-p)*(vp/(vp-vq)))
            if vq>=-1e-12:out.append(q)
            p,vp=q,vq
        poly=out
    return poly

def board_patch(a,b,board,jamb,sat):
    # Required patch is a nominal jamb-width strip at this board height,
    # independently fixed before inspecting either face. Entire board spans air.
    x0,x1=(-.71,-.59) if jamb=='jamb_left' else (.59,.71);z=BOARD_Z[board]
    boundary=[np.array(p) for p in ((x0,z),(x1,z),(x1,z+.20),(x0,z+.20))]
    def faces(mesh,sign):
        if not len(mesh):return []
        normals=sat.data(mesh)[1]
        return [t[:,[0,2]] for t,n in zip(mesh,normals) if n[1]*sign>1-1e-6 and np.max(abs(t[:,1]+.06))<=EPS]
    aa=faces(a,1);bb=faces(b,-1)
    aa=[clip(list(t),boundary) for t in aa];aa=[p for p in aa if area(p)>1e-12]
    bb=[clip(list(t),boundary) for t in bb];bb=[p for p in bb if area(p)>1e-12]
    required=.12*.20;tol=2*(.12+.20)*EPS
    a_area=sum(area(p) for p in aa);b_area=sum(area(p) for p in bb);covered=sum(area(clip(p,q)) for p in aa for q in bb)
    good=all(abs(v-required)<=tol for v in (a_area,b_area,covered))
    return {'passed':bool(good),'nominal_area_m2':required,'required_area_m2':required,'board_patch_area_m2':a_area,'jamb_patch_area_m2':b_area,'covered_area_m2':covered,'residue_m2':required-covered,'area_tolerance_m2':tol,'nominal_patch_xz':[p.tolist() for p in boundary],'axis':1,'sign':1,'plane':-.06,'scope':'Two fixed partial mounting patches; not full-board rear support'}

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    if a in BOARD_Z:return board_patch(by[a],by[b],a,b,sat)
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def opening_rays(faces):
    gaps=[];positive=[];permuted=faces[:,:,[0,2,1]]
    for x in (-.45,-.225,0,.225,.45):
        for z in (.20,.62,1.07,1.50):
            good=not any(-.15<v<.10 for v in g.heights(permuted,x,z));gaps.append({'x':x,'z':z,'passed':bool(good)})
        for z in (.40,.85,1.30):
            good=any(-.11<v<-.05 for v in g.heights(permuted,x,z));positive.append({'x':x,'z':z,'passed':bool(good)})
    return gaps,positive

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=7 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact four-frame/three-board inventory'],'interfaces':[]}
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
    datum=[];f=by['sill'];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
    for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
        hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;datum.append({'piece':'sill','z':z})
        if z is None or abs(z)>EPS:errors.append('Wrong authoring datum')
    gaps,positive=opening_rays(np.concatenate([f for _,f in nodes]))
    if not all(row['passed'] for row in gaps):errors.append('Window open strip blocked')
    if not all(row['passed'] for row in positive):errors.append('Required board missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':boxes,'interfaces':interfaces,'datum':datum,'gap_rays':gaps,'positive_board_rays':positive,'pairwise':pairs,'tolerance_m':EPS,'limitations':['Wall-mounted visual insert, no actual wall support or freestanding architectural installation. Sill bottom is authoring datum only.','Each board attached via two fixed .12x.20m jamb patches, not full-width support across opening.','Finite rays/contacts/convex pairs, no load/security/engineering/safety, functional barricade or engine acceptance.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=3;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['board_1'].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_jamb':not inspect([(n,f) for n,f in nodes if n!='jamb_left'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
