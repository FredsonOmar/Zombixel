"""138 read-only attribution of manually picked visible plate/grain regions.
Projection uses the actual inspection camera; picks are not photo measurements.
"""
from pathlib import Path
import hashlib,json,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment138';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=OUT/'attribution138.json';assert not target.exists();c=json.loads((OUT/'claim.json').read_text());capture=json.loads((OUT/'capture-after/manifest.json').read_text());assert sha(capture['model'])==capture['model_sha256'];helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];doc,blob=helper['read'](capture['model']);position=value(doc,blob,doc['meshes'][0]['primitives'][0]['attributes']['POSITION']);position=np.unique(position[c['outside_triangles']*3:],axis=0).astype(float);world=position[:,[0,2,1]];world[:,1]*=-1;scene=capture['scene'];camera=np.asarray(scene['camera_position']);forward=np.asarray(scene['target'])-camera;forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward);vectors=world-camera;depth=vectors@forward;focal=scene['lens']/36*800;pixels=np.stack((400+focal*(vectors@right)/depth,400-focal*(vectors@up)/depth),axis=1);surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));_,records=surface['recipe']();picks=[(474,341),(451,321),(506,352),(453,367),(354,425),(433,442)];rows=[]
    for pick in picks:
        i=int(np.argmin(np.sum((pixels-pick)**2,axis=1)));x,y=position[i,:2];heights=[]
        for j,row in enumerate(records):
            cx,cy=row['center'];rx,ry=row['radii'];s,co=np.sin(row['angle']),np.cos(row['angle']);u=((x-cx)*co+(y-cy)*s)/rx;v=(-(x-cx)*s+(y-cy)*co)/ry;dist=max((u*np.cos(a)+v*np.sin(a))/den for a,den in zip(row['phases'],row['denominators']));a,b,cc,d=row['tilt'];height=row['height']*max(min(.74+a*u+b*v,.80+cc*u+d*v),0)*np.clip((1-dist)*5,0,1)
            if height>0:heights.append({'record':j,'height_contribution':float(height),'role':row['role'],'center':row['center'],'radii':row['radii'],'normalized_distance':float(dist)})
        heights.sort(key=lambda row:row['height_contribution'],reverse=True);rows.append({'manual_pixel':pick,'nearest_projected_pixel':pixels[i].tolist(),'pixel_distance':float(np.linalg.norm(pixels[i]-pick)),'actual_position':position[i].tolist(),'original132_contributors_top5':heights[:5]})
    report={'source_model':capture['model'],'model_sha256':capture['model_sha256'],'source_render':capture['render'],'render_sha256':capture['render_sha256'],'manual_picks_not_segmentation':True,'projected_original127_contributions_not129_or_new138':True,'generator_sha256':sha(__file__),'picks':rows}
    with target.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    for row in rows:print(row['manual_pixel'],row['nearest_projected_pixel'],row['original132_contributors_top5'][:2])


if __name__=='__main__':main()
