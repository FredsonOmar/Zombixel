"""Strict supplement on exported slipway solids and complete surface support.
Finite sample grid; no engineering, collision or navigation claim.
"""
from pathlib import Path
import importlib.util
import hashlib
import json
import argparse
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
v=load('_slipway_strict_extract',ROOT/'ferramentas/industrial_gantry_crane/validation.py')
topology=load('_slipway_closed_solid',ROOT/'ferramentas/cemetery_columbarium/test_assets.py').topology

def heights(tris,x,y):
    t=np.asarray(tris,float);a=t[:,0];b=t[:,1];c=t[:,2];u=b-a;w=c-a
    det=u[:,0]*w[:,1]-u[:,1]*w[:,0];valid=np.abs(det)>1e-12;d=np.where(valid,det,1)
    p=x-a[:,0];q=y-a[:,1];s=(p*w[:,1]-q*w[:,0])/d;r=(u[:,0]*q-u[:,1]*p)/d
    valid &= (s>=-1e-8)&(r>=-1e-8)&(s+r<=1+1e-8)
    return a[valid,2]+s[valid]*u[valid,2]+r[valid]*w[valid,2]

def contact(piece,support,xy):
    for x,y in xy:
        p=heights(piece,x,y);s=heights(support,x,y)
        if not len(p) or not len(s):raise ValueError('Missing surface at '+str((x,y)))
        delta=float(min(p)-max(s))
        if abs(delta)>.001:raise ValueError('Gap/penetration '+str((x,y,delta)))
    return len(xy)

def run(path):
    reader,objects=v.extract(path);errors=[];checks={};controls={}
    deck=np.asarray(objects['Deck']['triangles']);alltri=np.concatenate([o['triangles'] for o in objects.values()])
    def check(label,fn):
        try:checks[label]=fn()
        except Exception as exc:errors.append(label+': '+str(exc))
    def closed():
        result=[topology({'name':n,'tri':np.asarray(o['triangles'])}) for n,o in objects.items()]
        if not all(row['passed'] for row in result):raise ValueError([r for r in result if not r['passed']])
        return len(result)
    check('closed positive components',closed)
    def grounded():
        for x in (-1.9,0,1.9):
            for y in (-3.8,0,3.8):
                h=heights(deck,x,y)
                if not len(h) or abs(min(h))>.001:raise ValueError((x,y,list(h)))
        return 9
    check('deck underside ground plane',grounded)
    for side in (-1,1):
        curb=np.asarray(objects['Curb '+str(side)]['triangles']);pad=np.asarray(objects['Pad '+str(side)]['triangles']);bollard=np.asarray(objects['Bollard '+str(side)]['triangles'])
        ys=sorted(set([-3.999,3.999,0]+[-4+i*8/25+dy for i in range(1,25) for dy in (-.07,-.025,0,.025,.07)]))
        xy=[(side*x,y) for x in (1.80,1.89,1.98) for y in ys]
        def curb_check(curb=curb,xy=xy,side=side):
            count=contact(curb,deck,xy)
            for label,delta in [('lift',.002),('buried',-.002)]:
                try:contact(curb+np.array([0,0,delta]),deck,xy)
                except ValueError:controls['curb '+str(side)+' '+label]=True
                else:raise ValueError('Displaced curb accepted')
            # A nominal plane under a grooved deck is the exact prior defect.
            flat=curb.copy();norm=np.cross(flat[:,1]-flat[:,0],flat[:,2]-flat[:,0]);down=norm[:,2]<-1e-8
            flat[down,:,2]=.7+.125*flat[down,:,1]
            try:contact(flat,deck,xy)
            except ValueError:controls['curb '+str(side)+' flat underside']=True
            else:raise ValueError('Flat underside accepted')
            return count
        check('curb '+str(side)+' bottom entire sampled groove profile',curb_check)
        pxy=[(side*x,y) for x in (1.23,1.43,1.63) for y in np.linspace(3.205,3.795,40)]
        def pad_check(pad=pad,pxy=pxy,side=side):
            count=contact(pad,deck,pxy)
            for label,delta in [('lift',.002),('buried',-.002)]:
                try:contact(pad+np.array([0,0,delta]),deck,pxy)
                except ValueError:controls['pad '+str(side)+' '+label]=True
                else:raise ValueError('Displaced pad accepted')
            return count
        check('pad '+str(side)+' full sampled sloping contact',pad_check)
        bxy=[(side*1.43+dx,3.5+dy) for dx,dy in [(0,0),(-.04,0),(.04,0),(0,-.04),(0,.04)]]
        check('bollard '+str(side)+' base to own pad',lambda b=bollard,p=pad,xy=bxy:contact(b,p,xy))
    def clear():
        samples=0
        for x in np.linspace(-1.10,1.10,13):
            for y in np.linspace(-3.95,3.95,101):
                local=heights(deck,x,y);whole=heights(alltri,x,y)
                if not len(local) or not len(whole) or abs(max(local)-max(whole))>.001:raise ValueError(('passage blocked',x,y))
                samples+=1
        cap=np.array([[[-1.2,-4,2],[1.2,-4,2],[1.2,4,2]],[[-1.2,-4,2],[1.2,4,2],[-1.2,4,2]]])
        assert max(heights(np.concatenate([alltri,cap]),0,0))>max(heights(deck,0,0))+.1
        controls['central passage synthetic cover']=True
        return {'samples':samples,'x':[-1.1,1.1],'y':[-3.95,3.95],'datum':'actual uppermost deck surface including grooves, full assembly retained'}
    check('complete central clear surface',clear)
    return {'passed':not errors,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tests':len(checks)+len(errors),'measurements':checks,'controls':controls,'errors':errors,'tolerance_m':.001,'limitations':['Finite sampled support, not structural certification or navigation.','Central passage width 2.2m; upper side pads are intentionally occupied.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--model',required=True);a=p.parse_args();r=run(Path(a.model));print(json.dumps(r,ensure_ascii=False));raise SystemExit(0 if r['passed'] else 1)
