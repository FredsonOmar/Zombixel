"""Secondary diagnostic: rectify visible flanking windows with the central-plane fit.
Absolute metric scale/depth is not established. Manual points are approximate.
"""
import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-10'
REF=ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
base=json.loads((OUT.parent/'review-09/reference-ratios09.json').read_text());inverse=np.linalg.inv(np.array(base['fitted_homography']))
POLYGONS={'left_middle':[[69,274],[158,303],[159,397],[67,366]],'right_middle':[[354,374],[395,390],[400,462],[355,449]]}
def rectify(p):
    v=(inverse@np.c_[np.array(p),np.ones(len(p))].T).T;return v[:,:2]/v[:,2:]
def measure(p):
    v=rectify(p);return {'center':v.mean(0).tolist(),'width':float((np.linalg.norm(v[1]-v[0])+np.linalg.norm(v[2]-v[3]))/2),'height':float((np.linalg.norm(v[3]-v[0])+np.linalg.norm(v[2]-v[1]))/2),'rectified_corners':v.tolist()}
def run():
    rng=np.random.default_rng(10021);records={}
    for name,points in POLYGONS.items():
        row=measure(points);row['manual_pixels']=points
        samples=[measure(np.array(points)+rng.uniform(-3,3,(4,2))) for _ in range(48)]
        row['sensitivity']={k:[min(x[k] for x in samples),max(x[k] for x in samples)] for k in ('width','height')}
        row['sensitivity_y_center']=[min(x['center'][1] for x in samples),max(x['center'][1] for x in samples)]
        row['offset_from_central_f1_center']=row['center'][1]-(.55+2.7+1.475);records[name]=row
    im=Image.open(REF).convert('RGB');im.load();d=ImageDraw.Draw(im);font=ImageFont.truetype('arial.ttf',18)
    for name,points in POLYGONS.items():
        d.line([tuple(p) for p in points]+[tuple(points[0])],fill='#00ffd5',width=3);d.text((points[0][0],points[0][1]-24),name,font=font,fill='#00ffd5')
    im.save(OUT/'flanking-landmarks10.png')
    report={'source':str(REF),'source_sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'central_fit_sha256':hashlib.sha256((OUT.parent/'review-09/reference-ratios09.json').read_bytes()).hexdigest(),'records':records,'selected_artistic_parameters':{'left':{'bay':10,'center_x':4.70,'width':1.45,'height':1.25,'module_y_offset':1.25},'right':{'bay':12,'center_x':9.75,'width':.96,'height':1.18,'module_y_offset':1.25},'opening_indices':[0,1,2,3],'top_infill':'No fifth staggered aperture: it would extend above the unchanged roof; unshown cap arrangement inferred'},'limits':['single-plane homography inherited from central windows; facade depth offsets can bias result','manual corners can mix reveal and sash edges; pixels approximate','same-shot frame2800 visually supports stagger, not a surveyed independent calibration','width and vertical offset proposed in existing arbitrary model units','equal stagger on unshown upper rows is extrapolated','not statistical confidence intervals; no gameplay floorplan inferred']}
    (OUT/'flanking-ratios10.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':run()
