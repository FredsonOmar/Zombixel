"""135: represent134 authored fine heights as actual local geometry on132.
Keep old base-normal/material, not134composed normal, to avoid double grain.
Artistic local experiment, not physical-scale reconstruction or gameplay asset.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment135'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sample_height(xy,field,bounds):
    x0,x1,y0,y1=bounds;h,w=field.shape;gx=np.clip((xy[:,0]-x0)/(x1-x0)*w-.5,0,w-1);gy=np.clip((xy[:,1]-y0)/(y1-y0)*h-.5,0,h-1);ix=np.minimum(gx.astype(int),w-2);iy=np.minimum(gy.astype(int),h-2);fx=gx-ix;fy=gy-iy
    return field[iy,ix]*(1-fx)*(1-fy)+field[iy,ix+1]*fx*(1-fy)+field[iy+1,ix]*(1-fx)*fy+field[iy+1,ix+1]*fx*fy


def main():
    target=Path(os.environ.get('GEO135_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned135output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));values=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];weights=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')))['subdivision_weights'](c['subdivisions_per_edge']);frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];tangents=runpy.run_path(str(Path(__file__).with_name('build_patch132.py')))['tangents'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    doc,blob=helper['read'](c['source132_model']);doc=copy.deepcopy(doc);old_bin=len(blob);p=doc['meshes'][0]['primitives'][0];indices=values(doc,blob,p['indices']).reshape(-1,3);attrs={k:values(doc,blob,i)[indices] for k,i in p['attributes'].items()};prefix=c['outside_triangle_count'];oldfine={k:a[prefix:].astype(float) for k,a in attrs.items()};assert len(oldfine['POSITION'])==c['fine_parent_triangle_count']
    fine={k:np.einsum('sck,fkd->fscd',weights,a).reshape(-1,a.shape[-1]) for k,a in oldfine.items()}
    base=fine['POSITION'].copy();field=np.load(c['source134_height'],allow_pickle=False).astype(float);delta=sample_height(base[:,:2],field,c['atlas_bounds'])*c['height_conversion_gain']
    actual_bounds=[float(base[:,0].min()),float(base[:,0].max()),float(base[:,1].min()),float(base[:,1].max())]
    edge_distance=np.minimum.reduce((base[:,0]-actual_bounds[0],actual_bounds[1]-base[:,0],base[:,1]-actual_bounds[2],actual_bounds[3]-base[:,1]))
    delta*=np.clip(edge_distance/c['geometry_edge_fade_width'],0,1)
    fine['POSITION'][:,2]+=delta;fine['POSITION']=fine['POSITION'].astype('<f4')
    # Macrogeometry is inherited132piecewise-linear surface plus this exactheight.
    # It does not include133fanfacets or134's composednormal, and adds no new RNG.
    xyz=np.concatenate((attrs['POSITION'][:prefix].reshape(-1,3),fine['POSITION']));uv=np.concatenate((attrs['TEXCOORD_0'][:prefix].reshape(-1,2),fine['TEXCOORD_0'])).astype('<f4');normal,_=frames(xyz,uv);newnormal=normal[prefix*3:];interpolated=fine['NORMAL'];interpolated/=np.linalg.norm(interpolated,axis=1)[:,None]
    bounds=c['finish_bounds'];distance=np.minimum.reduce((base[:,0]-bounds[0],bounds[1]-base[:,0],base[:,1]-bounds[2],bounds[3]-base[:,1]));blend=np.clip(distance/c['normal_edge_blend_width'],0,1)[:,None];n=newnormal*blend+interpolated*(1-blend);n/=np.linalg.norm(n,axis=1)[:,None];fine['NORMAL']=n;fine['TANGENT']=tangents(fine['POSITION'],n,fine['TEXCOORD_0'])
    merged={k:np.concatenate((a[:prefix].reshape(-1,a.shape[-1]),fine[k])).astype('<f4') for k,a in attrs.items()}
    for k,a in merged.items():p['attributes'][k],blob=helper['append'](doc,blob,a,{2:'VEC2',3:'VEC3',4:'VEC4'}[a.shape[-1]])
    p['indices'],blob=helper['append'](doc,blob,np.arange(len(merged['POSITION']),dtype='<u4'),'SCALAR','<u4',34963)
    target.mkdir();path=target/'candidate135.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(merged['POSITION'])//3,'source132_model':c['source132_model'],'source132_sha256':sha(c['source132_model']),'source134_height':c['source134_height'],'source134_height_sha256':sha(c['source134_height']),'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'old_bin_prefix_bytes':old_bin,'outside_triangles_with_all_attributes_exact':prefix,'fine_parent_triangles':len(oldfine['POSITION']),'fine_triangles':len(fine['POSITION'])//3,'subdivisions_per_edge':c['subdivisions_per_edge'],'height_conversion_gain':c['height_conversion_gain'],'height_delta_before_FLOAT32_min_max':[float(delta.min()),float(delta.max())],'geometry_edge_fade_width':c['geometry_edge_fade_width'],'actual_FLOAT_source_bounds':actual_bounds,'material':'Exact132material/base-normal1.65/colorroughness. Does not use134composednormal or UV3 to avoid double finegrain shading.','base_height_is':'Interpolated132macrogeometry, not another analyticmacroshape pass.','fine_volume_is':'New actualPOSITION.Z/normals/tangents from134savedheight, not only a normal map.','boundary_limit':'Openmixedresolutionpatch;geometricfitdoesnotcertifymanifold/physics/closedness.','integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('GEO135_BUILT',path,report['triangles'],report['sha256'],flush=True)


if __name__=='__main__':main()
