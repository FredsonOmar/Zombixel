"""Triangle-area support and bounded clearance for the authored helipad.
No engine/aviation/physical stability acceptance. Coordinates glTF Y-up.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('_helipad_interface_reader',HERE/'test_assets.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
TOL=.001

def tri(mesh):return mesh[0][mesh[1]]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def area(p):return abs(sum(cross(p[i],p[(i+1)%len(p)]) for i in range(len(p))))/2 if len(p)>2 else 0

def clip(poly,triangle):
    p=list(poly);orientation=1 if cross(triangle[1]-triangle[0],triangle[2]-triangle[0])>0 else -1
    for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
        if not p:break
        output=[];last=p[-1];ld=orientation*cross(b-a,last-a)
        for cur in p:
            cd=orientation*cross(b-a,cur-a)
            if (cd>=0)!=(ld>=0):output.append(last+(cur-last)*(ld/(ld-cd)))
            if cd>=0:output.append(cur)
            last,ld=cur,cd
        p=output
    return p

def faces(mesh,up):
    t=tri(mesh);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);return t[n[:,1]>(1e-12)] if up else t[n[:,1]<-1e-12]

def support(piece,deck):
    bottom=faces(piece,False);tops=faces(deck,True) if deck is not None else []
    total=covered=0.
    for b in bottom:
        bp=b[:,[0,2]];ba=area(bp);total+=ba
        for t in tops:
            tp=t[:,[0,2]]
            if np.any(bp.max(axis=0)<tp.min(axis=0)) or np.any(tp.max(axis=0)<bp.min(axis=0)):continue
            overlap=clip(bp,tp);oa=area(overlap)
            if oa<1e-12:continue
            bplane=np.linalg.solve(np.c_[bp,np.ones(3)],b[:,1]);tplane=np.linalg.solve(np.c_[tp,np.ones(3)],t[:,1])
            gap=np.c_[overlap,np.ones(len(overlap))]@(bplane-tplane)
            if np.all(np.abs(gap)<=TOL):covered+=oa
    if total<1e-8 or abs(covered-total)>max(1e-8,total*1e-5):raise ValueError({'projected_bottom_area':total,'supported_area':covered})
    return {'bottom_area_m2':total,'supported_area_m2':covered}

def moved(mesh,delta):return(mesh[0]+np.array(delta),mesh[1],mesh[2])
def seam(parts):
    deck=tri(parts['Deck']);approach=tri(parts['Approach'])
    def endfaces(t):return t[np.all(np.abs(t[:,:,2]-6.5)<1e-5,axis=1)]
    d=endfaces(deck);a=endfaces(approach)
    if not len(a) or not len(d):raise ValueError('No actual vertical shared interface')
    # Full projected triangle area of approach end is covered by pad end.
    sumarea=cover=0
    for at in a:
        ap=at[:,[0,1]];sumarea+=area(ap)
        for dt in d:cover+=area(clip(ap,dt[:,[0,1]]))
    if sumarea<.1 or abs(cover-sumarea)>1e-6:raise ValueError('Uncovered approach end')
    return {'interface_area_m2':sumarea,'covered_m2':cover,'plane_gltf_z':6.5}

def interference(parts):
    names=[n for n in parts if n.startswith(('H_','Ring_','Marker_'))];pairs=0
    for i,name in enumerate(names):
        for other in names[i+1:]:
            a,b=parts[name],parts[other];av,bv=a[0],b[0]
            vertical=min(av[:,1].max(),bv[:,1].max())-max(av[:,1].min(),bv[:,1].min())
            if vertical<1e-6:continue
            for at in faces(a,True):
                for bt in faces(b,True):
                    if area(clip(at[:,[0,2]],bt[:,[0,2]]))>1e-7:raise ValueError('Overlapping marking/marker: '+name+' / '+other)
            pairs+=1
    return {'tested_component_pairs':pairs}

def clearance(parts):
    deck=parts['Deck'];samples=0
    for x in np.linspace(-3.95,3.95,49):
        for z in np.linspace(-3.95,3.95,49):
            if x*x+z*z>3.95**2:continue
            base=v.top_height(deck,x,z)
            if base is None:raise ValueError('Landing disk has hole')
            for n,m in parts.items():
                h=v.top_height(m,x,z)
                if h is not None and h>base+.0015:raise ValueError('Unexpected obstruction: '+n)
            samples+=1
    return {'samples':samples,'disk_radius_m':3.95,'marking_relief_allowed_m':.0015,'complete_assembly_as_blockers':True}

def joints(parts):
    deck=parts['Deck'];count=0
    for axis in (0,2):
        for coord in (-5.5,5.5):
            for along in np.linspace(-2,2,9):
                p=[along,along];p[0 if axis==0 else 1]=coord
                h=v.top_height(deck,*p)
                if h is None or abs(h-.214)>.0002:raise ValueError('Joint not recessed')
                for delta in (-.03,.03):
                    q=p.copy();q[0 if axis==0 else 1]+=delta;hh=v.top_height(deck,*q)
                    if hh is None or abs(hh-.22)>.0002:raise ValueError('No joint shoulder')
                count+=1
    return {'joint_center_samples':count,'depth_m':.006,'width_m':.018}

def run(path):
    doc,blob,digest=v.load_glb(path);parts=v.extract(doc,blob);checks={};errors=[];controls={}
    def check(name,fn):
        try:checks[name]=fn()
        except Exception as e:errors.append(name+': '+str(e))
    def supported():
        result={}
        for name in v.REQUIRED[2:]:
            result[name]=support(parts[name],parts['Deck'])
            for label,delta in [('raised',(0,.002,0)),('buried',(0,-.002,0))]:
                try:support(moved(parts[name],delta),parts['Deck'])
                except ValueError:controls[name+' '+label]=True
                else:raise ValueError('Displacement accepted '+name)
            try:support(parts[name],None)
            except ValueError:controls[name+' deck removed']=True
            else:raise ValueError('Support removed accepted')
        return result
    check('full projected bottom coverage of every marking and marker',supported)
    def approach():
        r=seam(parts)
        altered=dict(parts);altered['Approach']=moved(parts['Approach'],(0,0,.002))
        try:seam(altered)
        except ValueError:controls['approach 2mm detached']=True
        else:raise ValueError('Detached approach accepted')
        return r
    check('approach actual full face joint',approach)
    def occupied():
        r=interference(parts);altered=dict(parts);altered['H_Duplicate']=parts['H_Left']
        try:interference(altered)
        except ValueError:controls['duplicated H rejected']=True
        else:raise ValueError('Overlapping paint accepted')
        return r
    check('marking and marker pairwise projected overlap',occupied)
    def free():
        r=clearance(parts);altered=dict(parts);altered['Synthetic obstruction']=v.box(-.3,.3,.22,.5,-.3,.3)
        try:clearance(altered)
        except ValueError:controls['landingdisk blocker rejected']=True
        else:raise ValueError('Blocker accepted')
        return r
    check('central landing disk clear above authored paint relief',free)
    check('four recessed joint profiles',lambda:joints(parts))
    return {'passed':not errors,'sha256':digest,'tests':5,'measurements':checks,'controls':controls,'errors':errors,'limitations':['Projected triangle contact coverage is exact within stated area tolerance for these planar faces, not load-bearing certification.','Landing disk and groove tests use finite samples; no flight, collision, navigation, certification or engine acceptance.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);a=p.parse_args();r=run(Path(a.model));print(json.dumps(r,ensure_ascii=False));raise SystemExit(0 if r['passed'] else 1)
