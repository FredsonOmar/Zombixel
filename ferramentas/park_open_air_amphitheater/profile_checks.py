"""Independent finite surface queries for the three terraced levels and stage.
Expected heights/radii and seam positions are fixed artist parameters, not candidate fits.
"""
from pathlib import Path
import argparse,json,math
import numpy as np
import acceptance as a


def first(meshes,x,y):
    origin=np.array([x,y,2.]);direction=np.array([0.,0.,-1.]);hits=[]
    for name,t in meshes.items():
        e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];h=np.cross(np.broadcast_to(direction,e2.shape),e2);det=np.einsum('ij,ij->i',e1,h)
        inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-10);s=origin-t[:,0];u=inv*np.einsum('ij,ij->i',s,h);q=np.cross(s,e1);v=inv*(q@direction);d=inv*np.einsum('ij,ij->i',e2,q)
        keep=(abs(det)>1e-10)&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(d>1e-8)
        if keep.any():hits.append((float(d[keep].min()),name))
    if not hits:return None
    d,name=min(hits);return dict(part=name,z=2.-d)


def queries():
    rows=[];levels=((2.4,3.3,.36),(3.3,4.2,.60),(4.2,5.1,.84))
    for row,(inner,outer,height) in enumerate(levels,1):
        for sector in range(1,9):
            theta=(sector-.5)*math.pi/8
            radius=(inner+outer)*.5*math.cos(math.pi/16)
            rows.append(dict(kind='terrace_center',xy=[radius*math.cos(theta),radius*math.sin(theta)],part=f'terrace_{row:02d}_sector_{sector:02d}',height=height))
        for seam in range(1,8):
            for sign in (-1,1):
                theta=seam*math.pi/8+sign*.001;radius=(inner+outer)*.5
                sector=seam if sign<0 else seam+1
                rows.append(dict(kind='angular_seam_pair',xy=[radius*math.cos(theta),radius*math.sin(theta)],part=f'terrace_{row:02d}_sector_{sector:02d}',height=height))
    for row,radius in ((1,3.3),(2,4.2)):
        for sector in range(1,9):
            theta=(sector-.5)*math.pi/8;boundary=radius*math.cos(math.pi/16)
            for sign in (-1,1):
                r=boundary+sign*.002;expected_row=row if sign<0 else row+1
                rows.append(dict(kind='radial_step_pair',xy=[r*math.cos(theta),r*math.sin(theta)],part=f'terrace_{expected_row:02d}_sector_{sector:02d}',height=levels[expected_row-1][2]))
    for x in (-1.5,0,1.5):
        for y in (-.6,0,.6):rows.append(dict(kind='stage',xy=[x,y],part='stage',height=.24))
    return rows


def probe(meshes,query):
    hit=first(meshes,*query['xy'])
    return dict(hit=hit,passed=hit is not None and hit['part']==query['part'] and abs(hit['z']-query['height'])<=a.T)


def evaluate(model):
    raw,parts,_=a.reader.load(model);m={k:v[0][:,:,[0,2,1]]*np.array([1,-1,1]) for k,v in parts.items()}
    rows=[];controls=[]
    for query in queries():
        measured=probe(m,query);rows.append(dict(**query,**measured))
        missing=probe({k:v for k,v in m.items() if k!=query['part']},query)
        x,y=query['xy'];cap=a.box([x-.0001,y-.0001,1.2],[x+.0001,y+.0001,1.3])
        capped=probe({**m,'__query_blocker__':cap},query)
        controls.append(dict(part=query['part'],missing_rejected=not missing['passed'],blocker_rejected=not capped['passed']))
    volumes=[dict(name='central_forecourt_gap',min=[-1.,1.,.02],max=[1.,1.4,1.]),dict(name='left_front_approach',min=[-3.5,-.7,.02],max=[-2.,-.1,1.]),dict(name='right_front_approach',min=[2.,-.7,.02],max=[3.5,-.1,1.])]
    clearance=a.clearance(m,volumes)
    return dict(passed=all(r['passed'] for r in rows) and all(r['missing_rejected'] and r['blocker_rejected'] for r in controls) and all(r['passed'] for r in clearance),sha256=a.sha(model),sample_count=len(rows),samples=rows,negative_controls=controls,clearance=clearance,dependencies={**a.dependencies(),Path(__file__).relative_to(a.ROOT).as_posix():a.sha(Path(__file__))},limitations=['Finite vertical samples verify named exposed tops and both sides of declared radial/angular transitions, not accessibility or collision navigation.','Conservative forecourt/approach boxes do not certify all audience paths, acoustics or occupancy.'])


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--model',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);args=ap.parse_args();claim=a.guard()
    model,report=args.model.resolve(),args.report.resolve()
    if not model.is_relative_to(a.OUT.resolve()) or not report.is_relative_to(a.OUT.resolve()) or report.exists() or model.is_symlink() or report.is_symlink():raise ValueError('Invalid staging paths')
    result=evaluate(model);assert a.guard()==claim
    with report.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False,default=a.encode)
    print(json.dumps({k:result[k] for k in ('passed','sha256','sample_count')}));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
