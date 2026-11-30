"""Bounded camera-only study on unchanged candidate69. No geometry inference.
Manual landmarks approximate visible central roof trim corners, not surveying.
Fit reuse is diagnostic only: residual on fitting points is not independent QA.
"""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'camera-study70'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SIZE=(1536,1024)
PIXELS=np.array(((374.,233.),(1168.,233.),(1200.,566.),(350.,566.)))
# Builder X,Yup,Zout -> imported Blender X,-Zout,Yup.
POINTS=np.array(((5.89,-4.515,3.13+.25*(4.515-4.05)/2.01+.03),
                 (9.11,-4.515,3.13+.25*(4.515-4.05)/2.01+.03),
                 (9.11,-6.06,3.41),(5.89,-6.06,3.41)))


def vectors(p):
    az,el,roll=p[3:6]
    forward=np.array((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)))
    right=np.cross(forward,(0.,0.,1.));right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    return right*math.cos(roll)+up*math.sin(roll),up*math.cos(roll)-right*math.sin(roll),forward


def projection(p):
    right,up,forward=vectors(p)
    delta=POINTS-p[:3]
    depth=delta@forward
    f=math.exp(p[6])
    if min(depth)<=.1:raise ValueError('Camera behind or too close to fitted plane')
    return np.column_stack((768+f*(delta@right)/depth,512-f*(delta@up)/depth))


def solve():
    p=np.array((7.5,-15.,12.,0.,-.70,0.,math.log(2700.)))
    low=np.array((6.,-45.,5.,-.18,-1.4,-.12,math.log(900.)))
    high=np.array((9.,-8.,35.,.18,-.20,.12,math.log(9000.)))
    damping=1e-2
    for _ in range(180):
        residual=(projection(p)-PIXELS).ravel()
        columns=[]
        for j in range(7):
            step=1e-5 if j<3 else 1e-6
            q=p.copy();q[j]+=step
            columns.append(((projection(q)-projection(p))/step).ravel())
        jacobian=np.column_stack(columns)
        delta=np.linalg.solve(jacobian.T@jacobian+damping*np.eye(7),-jacobian.T@residual)
        trial=np.clip(p+delta,low,high)
        try:score=np.sum((projection(trial)-PIXELS)**2)
        except ValueError:score=float('inf')
        if score<residual@residual:
            p=trial;damping=max(1e-8,damping*.4)
        else:damping=min(1e10,damping*5)
        if np.linalg.norm(delta)<1e-8:break
    return p


def main():
    if OUT.exists():
        assert sorted(p.name for p in OUT.iterdir())==['preparation-initial'],'Immutable camera study exists'
    previous=json.loads((BASE/'separate-profiles69/delivery69.json').read_text())
    for row in previous['models']:assert sha(row['path'])==row['sha256']
    reference=ROOT/'docs/main/references/soviet-buildings/user-canopy-correction65/user-top.png'
    p=solve();right,up,forward=vectors(p);pixels=projection(p)
    rms=float(np.sqrt(np.mean(np.sum((pixels-PIXELS)**2,axis=1))))
    assert rms<8.,rms
    OUT.mkdir(exist_ok=True)
    lower=np.array((6.,-45.,5.,-.18,-1.4,-.12,math.log(900.)))
    upper=np.array((9.,-8.,35.,.18,-.20,.12,math.log(9000.)))
    bound_hits=np.flatnonzero(np.isclose(p,lower,atol=1e-7,rtol=0)|np.isclose(p,upper,atol=1e-7,rtol=0)).tolist()
    data={'scope':'Camera-only approximate diagnostic, unchanged candidate69; no inferred geometry, lens recovery or human approval.',
          'model':previous['models'][1], 'reference':str(reference),'reference_sha256':sha(reference),'size':list(SIZE),
          'landmarks_blender_xyz':POINTS.tolist(),'manual_pixels':PIXELS.tolist(),'fitted_pixels':pixels.tolist(),
          'fitting_point_rms_pixels':rms,'camera_xyz':p[:3].tolist(),'camera_right':right.tolist(),'camera_up':up.tolist(),'camera_forward':forward.tolist(),
          'lens_mm':float(math.exp(p[6])*36/SIZE[0]),'sensor_width_mm':36,'bounds_hit':bound_hits,
          'STOP_sha256':sha('C:/Projects/regression-automation/state/STOP'),'limits':['Four approximate picked corners are fitting points, not independent validation.','Other roof parts have not been aligned or changed. Comparison may expose unresolved shape differences.','No original camera/lens or physical dimensions recovered.']}
    (OUT/'camera70.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('CAMERA70_FIT',rms,p.tolist(),flush=True)


if __name__=='__main__':main()
