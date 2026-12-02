"""Exact-box joints/bolt seating supplement; imported world triangles only."""
from pathlib import Path
import importlib.util
import hashlib
import json
import argparse
import numpy as np
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_billboard_joints_reader',HERE/'test_assets.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
TOL=.0005

def boxes(scene):
    result={}
    for name,o in scene.items():
        tri=o['tri']
        # Joined fasteners contain disjoint boxes; split edge-connected solids.
        vertices,ids=np.unique(np.round(tri.reshape(-1,3),6),axis=0,return_inverse=True);faces=ids.reshape(-1,3)
        remaining=set(range(len(faces)));components=[]
        while remaining:
            group={remaining.pop()};seen=set(faces[next(iter(group))]);changed=True
            while changed:
                changed=False
                for i in list(remaining):
                    if seen.intersection(faces[i]):remaining.remove(i);group.add(i);seen.update(faces[i]);changed=True
            components.append(tri[sorted(group)])
        for index,t in enumerate(components):
            p=t.reshape(-1,3);lo=p.min(axis=0);hi=p.max(axis=0)
            assert len(np.unique(np.round(p,6),axis=0))==8,(name,'not a box')
            assert len(t)==12 and np.all(hi-lo>1e-6)
            for point in p:assert np.all((np.abs(point-lo)<1e-5)|(np.abs(point-hi)<1e-5)),name
            result[name+(f'#{index}' if len(components)>1 else '')]={'lo':lo,'hi':hi,'tri':t,'name':name}
    return result

def intersections(parts):
    names=list(parts);bad=[]
    for i,a in enumerate(names):
        for b in names[i+1:]:
            overlap=np.minimum(parts[a]['hi'],parts[b]['hi'])-np.maximum(parts[a]['lo'],parts[b]['lo'])
            if np.all(overlap>TOL):bad.append([a,b,overlap.tolist()])
    return bad

def fasteners(parts):
    bolts=[o for n,o in parts.items() if n.startswith('Bolts#')];assert len(bolts)==8
    for b in bolts:
        plate=parts['Plate_L' if (b['lo'][0]+b['hi'][0])<0 else 'Plate_R']
        assert abs(b['lo'][2]-plate['hi'][2])<TOL,'floating/embedded bolt'
        assert np.all(b['lo'][:2]>=plate['lo'][:2]-TOL) and np.all(b['hi'][:2]<=plate['hi'][:2]+TOL),'bolt outside plate'
    return len(bolts)

def opening(parts):
    tri=np.concatenate([o['tri'] for o in parts.values()]);count=0
    for x in np.linspace(-1.65,1.65,9):
        for z in np.linspace(.65,1.95,7):
            if v.gantry.ray((x,-1,z),(0,1,0),tri) is not None:raise ValueError('opening blocked')
            count+=1
    return count

def run(path):
    _,raw=v.gantry.extract(path);scene=v.convert(raw);parts=boxes(scene);checks={};errors=[];controls={}
    def check(label,fn):
        try:checks[label]=fn()
        except Exception as exc:errors.append(label+': '+str(exc))
    def pair_check():
        bad=intersections(parts)
        if bad:raise ValueError(bad)
        duplicate=dict(parts);duplicate['synthetic duplicate']=parts['Panel']
        assert intersections(duplicate);controls['duplicate positive-volume rejected']=True
        return {'verified_axis_aligned_box_components':len(parts),'intersections':0,'tolerance_m':TOL}
    check('all box interference including exterior coplanar embedded solids',pair_check)
    def bolt_check():
        count=fasteners(parts);moved={k:dict(o) for k,o in parts.items()};victim=next(k for k in moved if k.startswith('Bolts#'));moved[victim]['lo']=moved[victim]['lo']+np.array([0,0,.002])
        try:fasteners(moved)
        except AssertionError:controls['lifted bolt rejected']=True
        else:raise ValueError('floating bolt accepted')
        missing={k:o for k,o in parts.items() if k!=victim}
        try:fasteners(missing)
        except AssertionError:controls['missing bolt rejected']=True
        else:raise ValueError('missing bolt accepted')
        return count
    check('each cosmetic fastener on plate and full footprint',bolt_check)
    def aperture():
        count=opening(parts);blocked=dict(parts);cap=np.array([[[-1.7,0,.6],[1.7,0,.6],[1.7,0,2]],[[-1.7,0,.6],[1.7,0,2],[-1.7,0,2]]]);blocked['synthetic cap']={'tri':cap}
        try:opening(blocked)
        except ValueError:controls['synthetic aperture cap rejected']=True
        else:raise ValueError('cap accepted')
        return {'rays':count,'x':[-1.65,1.65],'z':[.65,1.95],'direction':'+Y from y=-1'}
    check('clear opening between posts below board',aperture)
    return {'passed':not errors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tests':3,'measurements':checks,'controls':controls,'errors':errors,'limitations':['Exact AABB interference only after verifying all components are complete axis-aligned boxes; declared 0.5mm tolerance.','Open region finite samples only; not physical engineering or navigation.','Fasteners are cosmetic surface heads, not modeled through-bolts.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);a=p.parse_args();r=run(Path(a.model));print(json.dumps(r,ensure_ascii=False));raise SystemExit(0 if r['passed'] else 1)
