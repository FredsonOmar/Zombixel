"""Explicit exported GLB acceptance with finite controls and hash receipts."""
import argparse, hashlib, importlib.util, itertools, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
def load(path):
    spec = importlib.util.spec_from_file_location('meter_helper_' + path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

pods = load(ROOT / 'ferramentas/playground_stepping_pods/test_geometry.py')
shower = load(ROOT / 'ferramentas/public_outdoor_shower/test_geometry.py')
TOL = pods.TOL
# Authored Z-up coordinates, converted (x,y,z)->(x,z,-y) in glTF.
SOURCE = {
    'Pad': ((-.35,-.225,0),(.35,.225,.08)),
    'Post': ((-.045,-.045,.08),(.045,.045,1.22)),
    'Crosshead': ((-.32,-.12,1.22),(.32,.12,1.29)),
}
for side,x in [('Left',-.2),('Right',.2)]:
    SOURCE.update({
        side+'Back':((x-.12,.08,1.29),(x+.12,.12,1.63)),
        side+'Bottom':((x-.12,-.12,1.29),(x+.12,.08,1.36)),
        side+'Top':((x-.12,-.12,1.58),(x+.12,.08,1.63)),
        side+'SideL':((x-.12,-.12,1.36),(x-.10,.08,1.58)),
        side+'SideR':((x+.10,-.12,1.36),(x+.12,.08,1.58)),
        side+'Display':((x-.10,-.075,1.36),(x+.10,.08,1.58)),
    })

def gltf_bounds(lo,hi):
    return np.array([[lo[0],lo[2],-hi[1]],[hi[0],hi[2],-lo[1]]])

EXPECTED = {n:gltf_bounds(*v) for n,v in SOURCE.items()}
for side,x in [('Left',-.2),('Right',.2)]:
    EXPECTED[side+'Control'] = gltf_bounds((x-.014,-.15,1.311),(x+.014,-.12,1.339))

def cylinder_proof(t,name):
    vertices=np.unique(np.round(t.reshape(-1,3),7),axis=0)
    assert len(vertices)==32, ('cylinder vertices',name,len(vertices))
    cx=-.2 if name=='LeftControl' else .2
    r=np.linalg.norm(vertices[:,[0,1]]-np.array([cx,1.325]),axis=1)
    assert np.max(abs(r-.014))<TOL, ('radius',name)
    for z in (.12,.15):
        layer=vertices[abs(vertices[:,2]-z)<TOL][:,[0,1]]-np.array([cx,1.325])
        assert len(layer)==16, ('cylinder ring',name,z,len(layer))
        angles=np.sort(np.mod(np.arctan2(layer[:,1],layer[:,0]),2*np.pi))
        assert np.max(abs(np.diff(np.r_[angles,angles[0]+2*np.pi])-np.pi/8))<.001, ('ring spacing',name)

def check_geometry(parts):
    assert set(parts)==set(EXPECTED), ('names',sorted(set(parts)^set(EXPECTED)))
    shapes={}
    for name,t in parts.items():
        assert np.all(np.isfinite(t)), ('nonfinite',name)
        actual=np.array(pods.bounds(t))
        assert np.max(abs(actual-EXPECTED[name]))<TOL, ('bounds',name,actual.tolist(),EXPECTED[name].tolist())
        shapes[name]=pods.shape(t)
        if name.endswith('Control'): cylinder_proof(t,name)
        else: shower.box_proof(t)
    assert abs(pods.bounds(parts['Pad'])[0][1])<=TOL, 'pad datum'
    pairs=[]
    for a,b in itertools.combinations(sorted(parts),2):
        depth=pods.sat(shapes[a],shapes[b])
        assert depth<=TOL, ('interpenetration',a,b,depth)
        pairs.append({'a':a,'b':b,'sat_min_overlap_m':depth})
    return {'pieces':len(parts),'boxes':15,'controls':2,'pairs':pairs,'tolerance_m':TOL}

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',required=True,type=Path);args=p.parse_args()
    out={'passed':False,'model':str(args.model),'script_sha256':sha(Path(__file__)),
         'limitations':['Offline static resource acceptance only; no engine/runtime, physical or human aesthetic approval.']}
    try:
        out['sha256']=sha(args.model)
        deps=['ferramentas/street_double_parking_meter/geometry_acceptance.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
        out['dependency_hashes']={n:sha(ROOT/n) for n in deps}
        audit=pods.road.RoadAudit(args.model); resources=audit.run()
        assert not resources['errors'] and not resources['warnings'], resources
        parts,normals=pods.extract(audit)
        out['checks']=check_geometry(parts);out['normal_min_dot']=normals;out['resource_warnings']=resources['warnings']
        supplement=load(Path(__file__).with_name('geometry_acceptance.py'))
        # Supply this module's actual helpers rather than guessing model contracts.
        import types
        context=types.SimpleNamespace(**globals())
        out.update(supplement.accept(context,audit,parts,normals));out['passed']=True
    except Exception as exc: out['error']=repr(exc)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n',encoding='utf8')
    print('PASS' if out['passed'] else 'FAIL',args.report,out.get('error',''));return 0 if out['passed'] else 1

if __name__=='__main__':sys.exit(main())
