"""Parent-only original pump geometry and joints; never imported by producer."""
from pathlib import Path
import importlib.util,itertools,json,math,sys,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[2];EPS=1e-5

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
base=load('pump_surface_checker',ROOT/'ferramentas/rare_cure_vial/check_geometry.py')
g=base.g;common=base.common;flat=base.flat
FACET=.14*math.cos(math.pi/16)
BOXES={'plinth':((-.30,-.25,0),(.30,.25,.08)),'shoulder':((-.07,-.07,.84),(.07,.07,.96)),'pivot':((-.07,-.05,.96),(.07,.05,1.05)),'lever':((-.48,-.025,1),(-.07,.025,1.05)),'grip':((-.60,-.035,.995),(-.48,.035,1.055)),'spout':((FACET,-.024,.66),(.40,.024,.72)),'closed_tip':((.34,-.024,.59),(.40,.024,.66))}
ROUNDS={'flange':(24,.18,.08,.15,0),'body':(16,.14,.15,.84,math.pi/16)}
NAMES=set(BOXES)|set(ROUNDS)

def nominal(name):
    if name in BOXES:
        lo,hi=BOXES[name];v=np.array(list(itertools.product(*zip(lo,hi))))
        faces=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
    else:
        count,r,bottom,top,phase=ROUNDS[name];a=phase+np.arange(count)*2*np.pi/count
        v=np.array([(r*np.cos(t),r*np.sin(t),z) for z in (bottom,top) for t in a])
        faces=[list(range(count-1,-1,-1)),list(range(count,2*count))]
        faces += [[j,(j+1)%count,(j+1)%count+count,j+count] for j in range(count)]
    return v,[v[f] for f in faces]
# Scoped observer module adapter only; no source edits or producer geometry reused.
base.nominal=nominal

def fixture():return [(name,np.array([p[[0,k,k+1]] for p in nominal(name)[1] for k in range(1,len(p)-1)])) for name in sorted(NAMES)]
def shape(name,f,sat):return base.shape(name,f,sat)
def relations():
    disk=lambda n,r:n*r*r*math.sin(2*math.pi/n)/2
    return [('flange','plinth',2,-1,disk(24,.18)),('body','flange',2,-1,disk(16,.14)),('shoulder','body',2,-1,.14*.14),('pivot','shoulder',2,-1,.14*.10),('lever','pivot',0,1,.05*.05),('lever','grip',0,-1,.05*.05),('spout','body',0,-1,.048*.06),('closed_tip','spout',2,1,.06*.048)]
def interface(a,b,axis,sign,area,by,sat):
    if a not in by or b not in by or not len(by[a]) or not len(by[b]):return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);tol=p['area_tolerance_m2'];p['nominal_area_m2']=area
    p['passed']=bool(p['passed'] and abs(p['required_area_m2']-area)<=tol and abs(p['covered_area_m2']-area)<=tol)
    return p

def clearance(nodes,sat):
    # A bounded artistic gap below the closed spout, not human working clearance.
    lo=[.17,-.02,.30];hi=[.33,.02,.58];v=np.array(list(itertools.product(*zip(lo,hi))))
    ids=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]];probe=v[ids]
    blockers=[name for name,f in nodes if sat.positive_volume(probe,f)]
    return {'passed':not blockers,'blockers':blockers,'min':lo,'max':hi,'scope':'Declared conservative empty prism only; no water passage, use clearance or engineering certification'}

def inspect(nodes):
    by=dict(nodes);sat=common.helper();errors=[]
    if len(nodes)!=9 or set(by)!=NAMES:return {'passed':False,'errors':['Expected exact9part scene inventory'],'interfaces':[]}
    shapes=[shape(n,f,sat) for n,f in nodes]
    if not all(r['passed'] for r in shapes):errors.append('Independent nominal complete oriented surfaces differ')
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Volume or same-facing coplanar exterior overlap')
    interfaces=[]
    for a,b,axis,sign,area in relations():
        p=interface(a,b,axis,sign,area,by,sat);interfaces.append(dict(part=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete directed mounting footprint '+a+'->'+b)
    # All parts need a finite-area path to the grounded plinth, never a tangent edge.
    reached={'plinth'}
    for _ in range(9):
        for r in interfaces:
            if r['passed'] and (r['part'] in reached or r['support'] in reached):reached.update((r['part'],r['support']))
    if reached!=NAMES:errors.append('Part disconnected from grounded assembly')
    ground=np.unique(by['plinth'].reshape(-1,3),axis=0);ground=ground[abs(ground[:,2])<EPS]
    if len(ground)!=4 or not np.allclose(ground[:,2],0,atol=EPS,rtol=0):errors.append('Wrong plinth absolute datum')
    allf=np.concatenate([f for n,f in nodes]);span=allf.max(axis=(0,1))-allf.min(axis=(0,1))
    if not np.allclose(span,[1.,.50,1.055],atol=EPS,rtol=0) or abs(allf[:,:,2].min())>EPS:errors.append('Artistic envelope/global ground differs')
    open_gap=clearance(nodes,sat)
    if not open_gap['passed']:errors.append('Declared below-spout prism blocked')
    return {'passed':not errors,'errors':errors,'shapes':shapes,'interfaces':interfaces,'pairwise':pairs,'ground_vertices':ground.tolist(),'grounded_connected_parts':sorted(reached),'clearance':open_gap,'dimensions_artist_m':span.tolist(),'tolerance_m':EPS,'limitations':['Original static environmental visual prop, not operable pump, no hollow water passage or pressure/water simulation.','Planar mounting-footprint geometry and finite empty prism only, not stability/load/ergonomics/manufacture/sanitary/engineering/safety certification.','Analytical finish, artistic dimensions, no manufacturer/reference copied. Human appearance/engine/gameplay/collision/LODs pending.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();rows=[];empty=np.empty((0,3,3))
    for a,b,axis,sign,area in relations():
        shift=np.zeros(3);shift[axis]=sign*.002;row={'part':a,'support':b}
        for key,f in (('removed',empty),('gap',by[b]+shift),('penetrated',by[b]-shift)):
            changed=dict(by);changed[b]=f;row[key]=not interface(a,b,axis,sign,area,changed,sat)['passed']
        rows.append(row)
    # In-scope real blocker of a declared empty prism, not a primitive-only test.
    # Use the validated independent box recipe for the synthetic blocker.
    helper=load('pump_box_probe',ROOT/'ferramentas/portable_fuel_container/check_geometry.py')
    blocker=('clearance_blocker',helper.box([.20,-.01,.40],[.22,.01,.43]))
    checks={'missing_body':not inspect([(n,f) for n,f in nodes if n!='body'])['passed'],'raised_group':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_group':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'clearance_blocker':not clearance(nodes+[blocker],sat)['passed'],'blocker_removed':clearance(nodes,sat)['passed']}
    for n,f in nodes:
        changed=f.copy();changed[0]=changed[0,::-1]
        checks['reversed_'+n]=not shape(n,changed,sat)['passed'];checks['deleted_'+n]=not shape(n,f[1:],sat)['passed']
    return {'passed':bool(all(all(r[k] for k in ('removed','gap','penetrated')) for r in rows) and all(checks.values())),'interfaces':rows,'global':checks}
if __name__=='__main__':
    p=Path(sys.argv[1]);nodes=g.collect(p);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))));sys.exit(0 if r['passed'] else 1)
