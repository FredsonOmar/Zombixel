"""108 visible leading roll/end contour, local authored radii not measured hardware."""
from pathlib import Path
import copy,hashlib,json,math,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment108'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def geometry(triangulate):
    angles=[i*math.pi/12 for i in range(7)]
    poly=[(4.005,4.17),(4.075,4.17),(4.052,4.632)]+[(4.046+.006*math.cos(a),4.654+.006*math.sin(a)) for a in angles]+[(4.015,4.66),(4.005,4.642)]
    # Positive yz winding means outward cap normal +X.
    signed=sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))
    if signed<0:poly=poly[::-1]
    left=[(6.85+.018*(1-math.cos(a)),.018*(1-math.sin(a))) for a in angles]
    slices=left+[(15-x,trim) for x,trim in left[::-1]];rings=[]
    for x,trim in slices:
        rings.append(np.array([(x,y,z-trim*np.clip((z-4.632)/.028,0,1)) for y,z in poly],dtype=float))
    triangles=[]
    for ring,reverse in ((rings[0],True),(rings[-1],False)):
        for face in triangulate(ring[:,1:]):triangles.append(ring[list(face[::-1] if reverse else face)])
    for lower,upper in zip(rings,rings[1:]):
        for i in range(len(poly)):
            j=(i+1)%len(poly);quad=[lower[i],lower[j],upper[j],upper[i]];triangles.extend(([quad[0],quad[1],quad[2]],[quad[0],quad[2],quad[3]]))
    # Derive attributes from positions already rounded to exported FLOAT precision.
    result=np.asarray(triangles,dtype=np.float32).astype(float);assert result.shape==(332,3,3)
    return result


def main():
    target=Path(os.environ.get('ENVIRONMENT108_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment108 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('source_delivery','accepted_window','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');encode=load('build_inward95.py')['encode'];shape=geometry(load('build_frame94.py')['triangulate']);outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);mi=136;mesh=old['meshes'][mi];assert mesh['name']=='first_window_sill100' and len(mesh['primitives'])==1;p=mesh['primitives'][0];assert old['accessors'][p['indices']]['count']==60 and old['materials'][p['material']]['name']=='primary_window_white_frames'
        blob=h['add_mesh'](doc,original,mesh['name'],shape,p['material'],reuse_mesh=mi);doc['nodes']=copy.deepcopy(old['nodes']);doc['nodes'][0]['extras']['environment108']={'scope':c['scope'],'mesh':136,'old_triangles':20,'new_triangles':332,'net_triangles':312,'upper_leading_radius_artistic':.006,'plan_corner_radius_artistic':.018,'quarter_segments':6,'rear_fit_span_center_projection_106_retained':True,'no_hidden_hardware_reconstruction':True,'visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT108_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
