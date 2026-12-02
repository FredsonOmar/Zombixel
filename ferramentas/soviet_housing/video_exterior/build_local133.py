"""133 bounded connected face-facet study on132, not noise or slit carving.
Only two selected caps receive shallow piecewise-planar variation inside their rims.
Projected morphology is artistic; photo is not used as texture/depth data.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment133'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def barycentric(xy,triangle):
    a,b,c=np.asarray(triangle,dtype=float);v=b-a;w=c-a;d=xy-a;det=v[0]*w[1]-v[1]*w[0]
    u=(d[:,0]*w[1]-d[:,1]*w[0])/det;t=(v[0]*d[:,1]-v[1]*d[:,0])/det
    return np.column_stack((1-u-t,u,t))


def patch_mesh(spec):
    points=[[*p,0.] for p in spec['rim_uv']];triangles=[[0,i,i+1] for i in range(1,len(points)-1)]
    for x,y,z in spec['interior_uv_delta']:
        for index,tri in enumerate(triangles):
            w=barycentric(np.array([[x,y]]),np.asarray(points)[tri,:2])[0]
            if w.min()>1e-8:
                new=len(points);points.append([x,y,z]);a,b,c=tri;triangles[index:index+1]=[[a,b,new],[b,c,new],[c,a,new]];break
        else:raise ValueError('Interior face knot not strictly inside an existing triangle')
    return np.asarray(points),np.asarray(triangles)


def cap_delta(position,records,c):
    change=np.zeros(len(position));patches=[]
    for spec in c['face_patches']:
        row=records[spec['source127_record_index']];cx,cy=row['center'];rx,ry=row['radii'];s,co=np.sin(row['angle']),np.cos(row['angle'])
        x=position[:,0]-cx;y=position[:,1]-cy;u=(x*co+y*s)/rx;v=(-x*s+y*co)/ry
        candidate=(abs(u)<.8)&(abs(v)<.8)&(position[:,2]>4.5025);ids=np.flatnonzero(candidate)
        uv=np.column_stack((u[ids],v[ids]));points,tris=patch_mesh(spec);local=np.zeros(len(ids));assigned=np.zeros(len(ids),bool)
        for tri in tris:
            w=barycentric(uv,points[tri,:2]);inside=(w.min(axis=1)>=-1e-10)&~assigned
            local[inside]=w[inside]@points[tri,2];assigned|=inside
        distance=np.full(len(ids),-100.)
        for phase,denominator in zip(row['phases'],row['denominators']):
            distance=np.maximum(distance,(u[ids]*np.cos(phase)+v[ids]*np.sin(phase))/denominator)
        # Original127 side ramp begins at distance0.8. Variation dies before it.
        local*=np.clip((.78-distance)/.10,0,1)
        change[ids]+=local
        patches.append({'source127_record_index':spec['source127_record_index'],'original_center':row['center'],'original_radii':row['radii'],'source_angle':row['angle'],'connected_patch_uv_delta':points.tolist(),'triangles':tris.tolist(),'corners_touched':int(np.sum(local!=0))})
    return change,patches


def main():
    target=Path(os.environ.get('LOCAL133_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned133output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));values=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    records=json.loads(Path(c['recovered_recipe']).read_text())['records'];doc,blob=helper['read'](c['source_model']);doc=copy.deepcopy(doc);p=doc['meshes'][0]['primitives'][0];oldbin=len(blob)
    position=values(doc,blob,p['attributes']['POSITION']).copy();change,patches=cap_delta(position.astype(float),records,c);oldposition=position.copy();position[:,2]+=change
    # The refined rim and every other surface retain their exact original position.
    newnormal,newtangent=frames(position,values(doc,blob,p['attributes']['TEXCOORD_0']))
    normal=values(doc,blob,p['attributes']['NORMAL']).copy();tangent=values(doc,blob,p['attributes']['TANGENT']).copy()
    x0,x1,y0,y1=c['frame_envelope'];inside=(position[:,0]>=x0)&(position[:,0]<=x1)&(position[:,1]>=y0)&(position[:,1]<=y1)
    normal[inside]=newnormal[inside];tangent[inside]=newtangent[inside]
    for k,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:p['attributes'][k],blob=helper['append'](doc,blob,data,kind)
    target.mkdir();path=target/'candidate133.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'old_bin_prefix_bytes':oldbin,'changed_active_attributes':['POSITION.Z','NORMAL','TANGENT'],'connected_cap_patches':patches,'deltaZ_range_after_FLOAT32':[float((position[:,2]-oldposition[:,2]).min()),float((position[:,2]-oldposition[:,2]).max())],'corners_position_changed':int(np.sum(position[:,2]!=oldposition[:,2])),'source132_contour_preserved_outside_interior_caps':True,'no_slits_or_new_grain_placements':True,'material_unchanged':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('LOCAL133_BUILT',path,report['sha256'],flush=True)


if __name__=='__main__':main()
