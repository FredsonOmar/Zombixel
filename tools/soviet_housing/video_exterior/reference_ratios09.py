"""Manual frame landmarks and planar sensitivity study, not a surveyed reconstruction.

Fit a free facade homography for each tested central-window height. The prior
floor pitch/width set the arbitrary model coordinate scale; only ratios carry
information. No focal length, physical dimensions or camera calibration inferred.
"""
import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-09'
REF=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
# Manually read approximate aperture corners, order TL/TR/BR/BL, lower to upper.
PIXELS=np.array([[239,419],[300,439],[304,523],[240,512],[238,221],[296,250],[302,339],[239,320],[239,46],[284,77],[296,167],[239,145]],dtype=float)
def fit(height,source=PIXELS):
    world=np.array([[x,.55+2.7*f+1.475+sign*height/2] for f in (1,2,3) for x,sign in ((6.92,1),(8.08,1),(8.08,-1),(6.92,-1))])
    def normalize(p):
        center=p.mean(0);scale=np.sqrt(2)/np.linalg.norm(p-center,axis=1).mean();T=np.array([[scale,0,-scale*center[0]],[0,scale,-scale*center[1]],[0,0,1]])
        return (T@np.c_[p,np.ones(len(p))].T).T,T
    w,T=normalize(world);q,U=normalize(source);A=[]
    for (x,y,_),(u,v,_) in zip(w,q):A.extend([[-x,-y,-1,0,0,0,u*x,u*y,u],[0,0,0,-x,-y,-1,v*x,v*y,v]])
    _,_,V=np.linalg.svd(A);H=np.linalg.inv(U)@V[-1].reshape(3,3)@T;H/=H[2,2]
    p=(H@np.c_[world,np.ones(12)].T).T;p=p[:,:2]/p[:,2:]
    return float(np.sqrt(np.mean(np.sum((p-source)**2,axis=1)))),H,p

def run():
    heights=np.linspace(1.10,1.70,61);best=min((fit(h)[0],float(h)) for h in heights);err,H,pred=fit(best[1]);before,_,old=fit(1.75)
    rng=np.random.default_rng(9126);sensitivity=[]
    for _ in range(48):
        perturbed=PIXELS+rng.uniform(-3,3,PIXELS.shape)
        sensitivity.append(min((fit(h,perturbed)[0],float(h)) for h in heights)[1])
    source=Image.open(REF).convert('RGB');source.load();font=ImageFont.truetype('arial.ttf',15)
    panels=[]
    for label,points in (('08: altura relativa anterior',old),('09: altura relativa ajustada',pred)):
        im=source.copy();d=ImageDraw.Draw(im)
        for i in range(0,12,4):d.line([tuple(x) for x in points[i:i+4]]+[tuple(points[i])],fill='#ff4b45',width=2)
        for i,(x,y) in enumerate(PIXELS):d.ellipse((x-3,y-3,x+3,y+3),fill='#00ffd5');d.text((x+5,y-8),str(i+1),font=font,fill='#00ffd5')
        panels.append((label,im))
    board=Image.new('RGB',(1176,1084),'#ece9e2');d=ImageDraw.Draw(board);title=ImageFont.truetype('arial.ttf',22)
    for x,(label,im) in zip((8,592),panels):d.text((x,8),label,font=title,fill='#161616');board.paste(im,(x,48))
    board.save(OUT/'landmarks-ajuste09.jpg',quality=95)
    result={'source':str(REF),'source_sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'manual_landmarks_pixels':PIXELS.tolist(),'assumptions':{'floor_pitch_art_units':2.7,'window_width_art_units':1.16,'center_height_in_module':1.475,'shared_planar_facade':True,'equal_floor_pitch':True,'lens_distortion_not_estimated':True},'baseline_height':1.75,'baseline_height_to_pitch':1.75/2.7,'baseline_free_homography_rmse_pixels':before,'fitted_height':best[1],'fitted_height_to_pitch':best[1]/2.7,'fitted_free_homography_rmse_pixels':err,'fitted_homography':H.tolist(),'fitted_projected_landmarks':pred.tolist(),'sensitivity_uniform_landmark_perturbation_px':3,'sensitivity_runs':48,'sensitivity_fitted_height_min_max':[min(sensitivity),max(sensitivity)],'not_confidence_interval':True,'limits':['aperture corner picks approximate; trim/reveal and video compression uncertain','free homography fit on same points is diagnostic, not independent validation','height scale comes from existing arbitrary model pitch, not real measurements','not a camera or lens calibration','neighbor-window vertical offset remains research lead, not changed this round']}
    (OUT/'reference-ratios09.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':run()
