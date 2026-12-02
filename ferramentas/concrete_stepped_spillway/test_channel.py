"""Actual-triangle per-section clear-channel and positive boundary probes."""
from pathlib import Path
import importlib.util
import hashlib
import argparse
import json
import numpy as np
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_spillway_probe_reader',HERE/'test_assets.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
TOL=1e-5

def nearest(tris,origin,direction):
    origin=np.array(origin);direction=np.array(direction)
    a=tris[:,0];e1=tris[:,1]-a;e2=tris[:,2]-a;h=np.cross(np.broadcast_to(direction,e2.shape),e2);det=np.einsum('ij,ij->i',e1,h)
    usable=abs(det)>1e-12;inv=np.zeros_like(det);inv[usable]=1/det[usable]
    q0=origin-a;u=inv*np.einsum('ij,ij->i',q0,h);q=np.cross(q0,e1);vv=inv*(q@direction);t=inv*np.einsum('ij,ij->i',e2,q)
    good=usable&(u>=-1e-9)&(vv>=-1e-9)&(u+vv<=1+1e-9)&(t>=-1e-9)
    return float(t[good].min()) if np.any(good) else None

def run(path):
    meshes,warnings=v.load(path);tri={n:p[f] for n,(p,f) in meshes.items()};alltri=np.concatenate(list(tri.values()));records={};controls={};errors=[]
    for section in v.SECTIONS:
        bed=meshes['bed_'+section][0];left=meshes['curb_L_'+section][0];right=meshes['curb_R_'+section][0]
        lo=bed.min(axis=0);hi=bed.max(axis=0);inner_left=left[:,0].max();inner_right=right[:,0].min();count=sidecount=0
        try:
            for x in np.linspace(inner_left+.04,inner_right-.04,5):
                for y in np.linspace(lo[1]+.04,hi[1]-.04,5):
                    origin=[x,y,hi[2]+.42];hit=nearest(alltri,origin,[0,0,-1])
                    if hit is None or abs(hit-.42)>TOL:raise ValueError('channel capped or bed missing')
                    count+=1
                    cap=np.array([[[inner_left,y-.03,hi[2]+.2],[inner_right,y-.03,hi[2]+.2],[x,y+.03,hi[2]+.2]]])
                    negative=nearest(np.concatenate([alltri,cap]),origin,[0,0,-1])
                    if negative is None or negative>=.42-TOL:raise ValueError('synthetic cap not detected')
            for y in np.linspace(lo[1]+.04,hi[1]-.04,5):
                for side,edge,direction in [('L',inner_left,[-1,0,0]),('R',inner_right,[1,0,0])]:
                    x=(inner_left+inner_right)/2;expected=abs(edge-x)
                    hit=nearest(alltri,[x,y,hi[2]+.2],direction)
                    if hit is None or abs(hit-expected)>TOL:raise ValueError('missing positive side-wall hit '+side)
                    sidecount+=1
            controls[section+' synthetic cover rejected']=True
            missing=np.concatenate([t for n,t in tri.items() if n!='bed_'+section]);origin=[0,(lo[1]+hi[1])/2,hi[2]+.42]
            hit=nearest(missing,origin,[0,0,-1])
            if hit is not None and abs(hit-.42)<TOL:raise ValueError('missing bed accepted')
            controls[section+' floor removed rejected']=True
            records[section]={'clear_to_actual_bed_rays':count,'positive_curb_rays':sidecount,'z_origin_offset_m':.42,'inner_x_m':[float(inner_left),float(inner_right)],'y_interval_m':[float(lo[1]+.04),float(hi[1]-.04)]}
        except Exception as exc:errors.append(section+': '+str(exc))
    return {'passed':not errors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tests':len(v.SECTIONS),'measurements':records,'controls':controls,'errors':errors,'limitations':['Finite per-section rays supplement the exact proven-box clear prism; no fluid, hydraulic, safety, navigation or collision certification.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True,type=Path);a=p.parse_args();r=run(a.model);print(json.dumps(r));raise SystemExit(0 if r['passed'] else 1)
