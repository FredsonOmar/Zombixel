"""Parent extension: same-facing exported triangles and ground-datum controls.
No source writes; supports transformed box and convex lens triangle geometry.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import numpy as np
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_crossing_surface_reader',HERE/'test_assets.py')
v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
EPS=2e-6

def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def area(p):return abs(sum(cross(p[i],p[(i+1)%len(p)]) for i in range(len(p))))/2 if len(p)>2 else 0.
def clip(poly,triangle):
    result=list(poly);sign=1 if cross(triangle[1]-triangle[0],triangle[2]-triangle[0])>0 else -1
    for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
        if not result:break
        output=[];last=result[-1];ld=sign*cross(b-a,last-a)
        for cur in result:
            cd=sign*cross(b-a,cur-a)
            if (cd>=0)!=(ld>=0):output.append(last+(cur-last)*(ld/(ld-cd)))
            if cd>=0:output.append(cur)
            last,ld=cur,cd
        result=output
    return result

def surfaces(parts):
    prepared={}
    for name,p in parts.items():
        t=p['v'][p['f']];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
        prepared[name]=(t,n,t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0))
    pairs=0;tested=0
    names=list(prepared)
    for i,a in enumerate(names):
        at,an,alo,ahi=prepared[a]
        for b in names[i+1:]:
            bt,bn,blo,bhi=prepared[b];pairs+=1
            if np.any(np.minimum(ahi,bhi)-np.maximum(alo,blo)<-EPS):continue
            for t,n in zip(at,an):
                candidates=np.flatnonzero(bn@n>1-1e-7)
                for j in candidates:
                    other=bt[j]
                    if np.max(np.abs((other-t[0])@n))>EPS:continue
                    tested+=1;axes=[k for k in range(3) if k!=int(np.argmax(abs(n)))]
                    p=t[:,axes];q=other[:,axes]
                    # Opposing ends of adjacent FLOAT-exported stripe boxes
                    # can differ by <0.1 micron. Keep the same 2 micron export
                    # tolerance used by the source proof, not literal zero.
                    if np.any(np.minimum(p.max(axis=0),q.max(axis=0))-np.maximum(p.min(axis=0),q.min(axis=0))<=EPS):continue
                    if area(clip(p,q))>1e-9:raise ValueError('Same-facing positive-area coincident triangles: '+a+' / '+b)
    return {'component_pairs':pairs,'coplanar_triangle_pairs_examined':tested,'distance_and_projected_boundary_tolerance_m':EPS,'projected_area_tolerance_m2':1e-9}

def ground(parts):
    if 'ballast' not in parts or abs(parts['ballast']['v'][:,1].min())>.001:raise ValueError('Missing/floating/buried whole-assembly ground support')

def moved(p,delta):return dict(p,v=p['v']+np.array(delta))

def run(path):
    raw,doc,parts=v._box.load_glb(path);checks={};controls={};errors=[]
    def reject(label,fn):
        try:fn()
        except ValueError:controls[label]=True
        else:raise ValueError('Invalid control accepted: '+label)
    try:
        checks['same-facing external surface overlap']=surfaces(parts)
        for label,part in [('box','deck_0'),('convex lens','signal_A_lens_0')]:
            mutated=dict(parts);mutated['duplicated '+label]=parts[part]
            reject('duplicate '+label,lambda mutated=mutated:surfaces(mutated))
        # Two complete boxes meeting on a same-facing plane; overlap observer
        # must not require positive 3D volume to detect their exterior overlap.
        victim=parts['deck_0'];mutated=dict(parts)
        mutated['same-facing slab extension']=moved(victim,(0,0,2.9))
        reject('partially overlapping same-facing slab',lambda:surfaces(mutated))
    except Exception as exc:errors.append('surface observer: '+str(exc))
    try:
        ground(parts);checks['absolute ground datum']={'gltf_y_m':0,'tolerance_m':.001}
        for delta in (.002,-.002):
            mutated={name:moved(p,(0,delta,0)) for name,p in parts.items()}
            reject('whole assembly offset '+str(delta),lambda mutated=mutated:ground(mutated))
        reject('ballast support missing',lambda:ground({n:p for n,p in parts.items() if n!='ballast'}))
    except Exception as exc:errors.append('ground observer: '+str(exc))
    return {'passed':not errors,'sha256':hashlib.sha256(raw).hexdigest(),'tests':2,'measurements':checks,'controls':controls,'errors':errors,'limitations':['Same-facing area checks are on actual transformed planar triangles; positive-volume checks remain in the original shape audit.','Ground datum is geometric, not physical stability or engine collision.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);a=p.parse_args();r=run(Path(a.model));print(json.dumps(r,ensure_ascii=False));raise SystemExit(0 if r['passed'] else 1)
