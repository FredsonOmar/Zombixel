"""Approximate a pinhole comparison camera from existing manual frame03 corners.

No asset writes or warping of reference pixels. Fixed image center/square pixels,
no lens distortion; model proportions are artistic. This is a fit to the same
picked points, not independent validation or recovery of the original camera.
"""
import hashlib,json,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-16'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SIZE=(576,1024);CENTER=np.array(SIZE)/2

def dataset():
    central=json.loads((OUT.parent/'review-09/reference-ratios09.json').read_text())
    flanks=json.loads((OUT.parent/'review-10/flanking-ratios10.json').read_text())
    world=[[x,-4.5,.55+2.7*f+1.475+sign*1.37/2] for f in (1,2,3) for x,sign in ((6.92,1),(8.08,1),(8.08,-1),(6.92,-1))]
    pixels=list(central['manual_landmarks_pixels'])
    for side,key in (('left','left_middle'),('right','right_middle')):
        p=flanks['selected_artistic_parameters'][side];cx=p['center_x'];w=p['width'];cy=.55+2.7+1.475+p['module_y_offset'];h=p['height']
        world.extend([[x,-4.5,y] for x,y in ((cx-w/2,cy+h/2),(cx+w/2,cy+h/2),(cx+w/2,cy-h/2),(cx-w/2,cy-h/2))]);pixels.extend(flanks['records'][key]['manual_pixels'])
    return np.array(world,float),np.array(pixels,float),central

def basis(yaw,pitch,roll):
    forward=np.array([math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)])
    right=np.array([math.cos(yaw),-math.sin(yaw),0.]);up=np.cross(right,forward)
    r=right*math.cos(roll)+up*math.sin(roll);u=-right*math.sin(roll)+up*math.cos(roll)
    return np.stack((r,-u,forward))

def project(params,world):
    rotation=basis(*params[3:6]);q=(world-params[:3])@rotation.T
    f=math.exp(params[6]);return q[:,:2]/q[:,2,None]*f+CENTER,q[:,2]

def initial_from_homography(H,f):
    K=np.array([[f,0,CENTER[0]],[0,f,CENTER[1]],[0,0,1.]])
    B=np.linalg.inv(K)@H;scale=2/(np.linalg.norm(B[:,0])+np.linalg.norm(B[:,1]))
    r1=B[:,0]*scale;r3=B[:,1]*scale;r2=np.cross(r3,r1)
    u,_,v=np.linalg.svd(np.stack((r1,r2,r3),axis=1));R=u@v
    if np.linalg.det(R)<0:R[:,-1]*=-1
    C=np.array([0,-4.5,0])-R.T@(B[:,2]*scale)
    forward=R[2];yaw=math.atan2(forward[0],forward[1]);pitch=math.asin(np.clip(forward[2],-1,1))
    base=basis(yaw,pitch,0);roll=math.atan2(np.dot(R[0],-base[1]),np.dot(R[0],base[0]))
    return np.r_[C,yaw,pitch,roll,math.log(f)]

def optimize(start,world,pixels,iterations=160):
    p=start.copy();lam=.001;history=[]
    # Keep the inspection viewpoint above the model's floor. A free fit tried
    # an underground camera, demonstrating that this is not lens calibration.
    lower=np.array([-120,-150,.8,-1.5,-.6,-.45,math.log(250.)]);upper=np.array([50,-5.0,2.5,1.5,1.2,.45,math.log(6000.)])
    def error(q):
        pred,depth=project(q,world)
        if np.min(depth)<=.5:return np.full(pixels.size,1e5)
        return (pred-pixels).ravel()
    p=np.clip(p,lower,upper);r=error(p)
    for _ in range(iterations):
        J=[]
        for j in range(7):
            step=1e-5*max(1,abs(p[j]));q=p.copy();q[j]+=step;J.append((error(q)-r)/step)
        J=np.stack(J,axis=1);A=J.T@J
        delta=np.linalg.solve(A+lam*np.diag(np.maximum(np.diag(A),1e-8)),-J.T@r)
        q=np.clip(p+delta,lower,upper);s=error(q)
        if np.dot(s,s)<np.dot(r,r):
            p=q;r=s;lam=max(lam*.4,1e-9);history.append(float(np.dot(r,r)))
            if np.linalg.norm(delta)<1e-9:break
        else:lam=min(lam*5,1e12)
    return p,float(np.sqrt(np.mean(r.reshape(-1,2)**2)*2)),history

def run():
    assert json.loads((OUT/'production-claim.json').read_text())['owner']=='soviet-housing-conversation-video-exterior'
    world,pixels,central=dataset();H=np.array(central['fitted_homography'])
    trials=[]
    # Central12 used for fitting. Flanking8 are withheld from optimization, though
    # their model dimensions were previously inferred from the same photograph.
    for focal in (650.,1000.,1500.,2200.,3500.):
        start=initial_from_homography(H,focal);p,rmse,history=optimize(start,world[:12],pixels[:12]);trials.append((rmse,p,history))
    rmse,p,history=min(trials,key=lambda x:x[0]);pred,depth=project(p,world)
    direction=np.array([4.7,9.5,4.25]);direction/=np.linalg.norm(direction)
    yaw=math.atan2(direction[0],direction[1]);pitch=math.asin(direction[2])
    # Original hero:32mm with AUTO sensor and portrait height corresponds to a
    # focal projection of32*1024/36; native projection parity is checked later.
    old=np.array([3.,-14.,1.55,yaw,pitch,0.,math.log(32*1024/36)])
    oldpred,_=project(old,world)
    f=math.exp(p[6]);R=basis(*p[3:6]);receipt={'status':'approximate comparison camera, original model/light preserved','fit_inputs':'central12 manual corners only; flank8 held out of optimization','world_blender_xyz':world.tolist(),'manual_pixels':pixels.tolist(),'fit_indices':list(range(12)),'withheld_indices':list(range(12,20)),'fitted_parameters':p.tolist(),'camera_xyz':p[:3].tolist(),'camera_forward':R[2].tolist(),'camera_right':R[0].tolist(),'camera_up':(-R[1]).tolist(),'focal_pixels':f,'horizontal_sensor_width_mm':36,'lens_mm_for_horizontal_sensor':f*36/SIZE[0],'resolution':list(SIZE),'principal_point':CENTER.tolist(),'fit_rmse_pixels':rmse,'withheld_rmse_pixels':float(np.sqrt(np.mean(np.sum((pred[12:]-pixels[12:])**2,axis=1)))),'old_analytic_rmse_pixels':float(np.sqrt(np.mean(np.sum((oldpred-pixels)**2,axis=1)))),'fitted_projected_pixels':pred.tolist(),'old_analytic_projected_pixels':oldpred.tolist(),'old_analytic_parameters':old.tolist(),'minimum_landmark_depth':float(min(depth)),'cost_history':history,'trial_rmse_pixels':[r[0] for r in trials],'source_hashes':{str(path.relative_to(ROOT)).replace('\\','/'):sha(path) for path in (Path(__file__),OUT.parent/'review-09/reference-ratios09.json',OUT.parent/'review-10/flanking-ratios10.json',Path(central['source']))},'limits':['Pinhole fit to manually chosen model-relative corners; not independent proof or physical lens recovery.','Fixed centered principal point and square pixels; no lens distortion, video crop/stabilization recovery or metric scale.','Upper extrapolation/artistic window dimensions can bias the camera.','Withheld corners are not independent ground truth: their model dimensions were earlier derived from the same image.','Entrance is not fitted and may reveal remaining geometric mismatch; light/context remain unchanged.']}
    receipt['camera_height_constraint_art_units']=[.8,2.5]
    receipt['limits'].append('Height constraint is a feasible inspection choice in model units, not evidence of real camera height. Unconstrained attempt is preserved separately and rejected for falling below ground.')
    target=OUT/'camera-fit16-constrained.json';assert not target.exists();target.write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps({k:receipt[k] for k in ('camera_xyz','camera_forward','lens_mm_for_horizontal_sensor','fit_rmse_pixels','withheld_rmse_pixels','old_analytic_rmse_pixels','trial_rmse_pixels')},indent=2))
if __name__=='__main__':run()
