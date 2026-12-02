"""131 local contour/short-face cut study on the actual129 sample.
No global resampling, new aggregate placement, height boost or color/light change.
Only visible projected grouping is studied; cuts are artistic, not measured cracks.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment131'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def distance_to_polyline(xy,points):
    result=np.full(len(xy),np.inf)
    for a,b in zip(points[:-1],points[1:]):
        a=np.asarray(a);v=np.asarray(b)-a;t=np.clip(np.sum((xy-a)*v,axis=1)/np.dot(v,v),0,1)
        result=np.minimum(result,np.linalg.norm(xy-a-t[:,None]*v,axis=1))
    return result


def main():
    target=Path(os.environ.get('PATCH131_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned131output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))
    values=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values']
    frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames']
    encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    doc,blob=helper['read'](c['source_model']);old_length=len(blob);doc=copy.deepcopy(doc);p=doc['meshes'][0]['primitives'][0]
    position=values(doc,blob,p['attributes']['POSITION']).copy();oldz=position[:,2].copy();xy=position[:,:2].astype(float)
    x0,x1,y0,y1=c['position_envelope'];inside=(xy[:,0]>=x0)&(xy[:,0]<=x1)&(xy[:,1]>=y0)&(xy[:,1]<=y1)
    # Preserve the actual selected group's highest existing vertex and its neighbourhood.
    ids=np.flatnonzero(inside);peak=ids[np.argmax(oldz[ids])];anchor=xy[peak].copy()
    cuts=np.zeros(len(position),float)
    for cut in c['cuts']:
        distance=distance_to_polyline(xy,cut['points'])
        cuts=np.maximum(cuts,np.maximum(1-distance/cut['half_width'],0)*cut['depth'])
    cuts*=np.clip((oldz-4.5018)/.0014,0,1)
    cuts*=np.clip((np.linalg.norm(xy-anchor,axis=1)-.003)/.003,0,1)
    cuts[~inside]=0;position[:,2]-=cuts
    normal,tangent=frames(position,values(doc,blob,p['attributes']['TEXCOORD_0']))
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:p['attributes'][key],blob=helper['append'](doc,blob,data,kind)
    target.mkdir();path=target/'candidate131.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,
            'source_model':c['source_model'],'source_sha256':sha(c['source_model']),
            'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),
            'old_bin_prefix_bytes':old_length,'changed_active_attributes':['POSITION.Z','NORMAL','TANGENT'],
            'position_envelope':c['position_envelope'],'normal_tangent_envelope':c['normal_tangent_envelope'],
            'peak_anchor_xy':anchor.tolist(),'peak_height_source':float(oldz[peak]),'peak_height_final':float(position[peak,2]),
            'max_cut_depth_after_float32':float((oldz-position[:,2]).max()),
            'corners_with_changed_position':int(np.sum(oldz!=position[:,2])),
            'cuts':c['cuts'],'new_aggregates_or_height_boost':False,'material_unchanged':True,
            'open_heightfield_no_hidden_geometry':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('PATCH131_BUILT',path,report['sha256'],flush=True)


if __name__=='__main__':main()
