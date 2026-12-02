"""Parent supplement: resource integrity, absolute datum and full box seating.
Exact box logic is enabled only after proving transformed corners/faces/winding.
These are geometry checks, not structural/acoustic/engine certification.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path)
    v=importlib.util.module_from_spec(s);s.loader.exec_module(v);return v

v=load('_barrier_quality_reader',HERE/'test_assets.py')
resource=load('_barrier_resource_audit',ROOT/'ferramentas/hospital_corridors/validate.py')
TOL=.001

def boxes(parts):
    result={}
    for name,p in parts.items():
        ok,reason,bounds=v.box_proof(p)
        if not ok:raise ValueError(name+': '+reason)
        result[name]=bounds
    return result

def datum(parts):
    for i in range(1,5):
        name=f'Footing_{i}'
        if name not in parts or abs(parts[name][0][1])>TOL:
            raise ValueError('Missing/floating/buried ground support '+name)

def seating(parts):
    count=0
    for i in range(1,5):
        for a,b in [(f'Base_plate_{i}',f'Footing_{i}'),(f'Post_{i}',f'Base_plate_{i}')]:
            if a not in parts or b not in parts:raise ValueError('Missing specific support '+a+' / '+b)
            alo,ahi=parts[a];blo,bhi=parts[b]
            if abs(alo[1]-bhi[1])>TOL:raise ValueError('Floating or buried seat '+a)
            if np.any(alo[[0,2]]<blo[[0,2]]-TOL) or np.any(ahi[[0,2]]>bhi[[0,2]]+TOL):
                raise ValueError('Seat footprint beyond support '+a)
            count+=1
    return count

def interference(parts):
    names=list(parts);pairs=0
    for i,a in enumerate(names):
        alo,ahi=parts[a]
        for b in names[i+1:]:
            blo,bhi=parts[b];ext=np.minimum(ahi,bhi)-np.maximum(alo,blo);pairs+=1
            if np.all(ext>v.EPS):raise ValueError('Positive-volume overlap '+a+' / '+b)
            for axis in range(3):
                uv=[k for k in range(3) if k!=axis]
                if np.all(ext[uv]>v.EPS):
                    if abs(alo[axis]-blo[axis])<=v.EPS or abs(ahi[axis]-bhi[axis])<=v.EPS:
                        raise ValueError('Same-facing coplanar surfaces '+a+' / '+b)
    return pairs

def shifted(parts,name,delta):
    out=dict(parts);out[name]=tuple(x+np.array(delta) for x in parts[name]);return out

def run(path):
    raw,doc,parts=v.load_glb(path);proof=boxes(parts);errors=[];checks={};controls={}
    def check(label,fn):
        try:checks[label]=fn()
        except Exception as exc:errors.append(label+': '+str(exc))
    def reject(label,fn):
        try:fn()
        except ValueError:controls[label]=True
        else:raise ValueError('Invalid mutation accepted: '+label)
    def resources():
        a=resource.Audit(path.resolve());r=a.run()
        if a.errors:raise ValueError(a.errors)
        # Explicitly retain nonfatal scope/omitted-tangent warnings. No maps are used.
        return {'metrics':r['metrics'],'warnings':r['warnings'],'normal_map_basis_verified':False}
    check('GLB resource audit',resources)
    def ground():
        datum(proof)
        for i in range(1,5):
            for delta in (.002,-.002):
                reject(f'footing {i} absolute datum {delta}',lambda i=i,delta=delta:datum(shifted(proof,f'Footing_{i}',(0,delta,0))))
        whole={n:tuple(p+np.array([0,.002,0]) for p in b) for n,b in proof.items()}
        reject('whole assembly floats',lambda:datum(whole))
        return {'ground_footings':4,'datum_gltf_y_m':0,'tolerance_m':TOL}
    check('absolute ground datum',ground)
    def seats():
        count=seating(proof)
        for i in range(1,5):
            for a,b in [(f'Base_plate_{i}',f'Footing_{i}'),(f'Post_{i}',f'Base_plate_{i}')]:
                for delta in (.002,-.002):
                    reject(a+f' seat {delta}',lambda a=a,delta=delta:seating(shifted(proof,a,(0,delta,0))))
                removed={n:p for n,p in proof.items() if n!=b}
                reject(a+' specific support removed',lambda removed=removed:seating(removed))
        return {'fully_contained_seated_pairs':count,'gap_and_penetration_tolerance_m':TOL}
    check('full-footprint base and post seating',seats)
    def overlaps():
        pairs=interference(proof);duplicate=dict(proof);duplicate['Duplicated panel']=proof['Opaque_panel_1']
        reject('duplicated real panel',lambda:interference(duplicate))
        buried=shifted(proof,'Post_1',(0,-.002,0))
        reject('buried post vs plate',lambda:interference(buried))
        # Adjacent panel shifted onto first panel's front plane: coplanar exterior
        # faces overlap although the solids are only partially coincident.
        bad=shifted(proof,'Opaque_panel_2',(-.15,0,0))
        reject('same-facing overlapping panel surfaces',lambda:interference(bad))
        return {'verified_boxes':len(proof),'all_pairs':pairs,'overlap_tolerance_m':v.EPS}
    check('exact proven-box pair observer with negative controls',overlaps)
    return {'passed':not errors,'sha256':hashlib.sha256(raw).hexdigest(),'tests':4,'measurements':checks,'controls':controls,'errors':errors}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);a=p.parse_args()
    r=run(Path(a.model));print(json.dumps(r,ensure_ascii=False));raise SystemExit(0 if r['passed'] else 1)
