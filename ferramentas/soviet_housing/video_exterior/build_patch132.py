"""132 local analytic resampling of original127/129 forms, without131 cuts.
Retessellate selected coarse cells4x; preserve all outside corner attributes.
The fine boundary stays on the prior surface; not a closed-manifold certificate.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment132'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tangents(position,normal,uv):
    tri=position.reshape(-1,3,3).astype(float);n=normal.reshape(-1,3,3);tex=uv.reshape(-1,3,2).astype(float)
    e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];d1=tex[:,1]-tex[:,0];d2=tex[:,2]-tex[:,0];det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    gt=(e1*d2[:,1,None]-e2*d1[:,1,None])/det[:,None];gb=(e2*d1[:,0,None]-e1*d2[:,0,None])/det[:,None]
    t=gt[:,None,:]-n*np.sum(n*gt[:,None,:],axis=2)[:,:,None];t/=np.linalg.norm(t,axis=2)[:,:,None]
    w=np.where(np.sum(np.cross(n,t)*gb[:,None,:],axis=2)>=0,1.,-1.)
    return np.concatenate((t,w[:,:,None]),axis=2).reshape(-1,4)


def main():
    target=Path(os.environ.get('PATCH132_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned132output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))
    prior=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')));values=prior['values']
    surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')))
    frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames']
    encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    doc,blob=helper['read'](c['source_model']);old_bin=len(blob);doc=copy.deepcopy(doc);p=doc['meshes'][0]['primitives'][0]
    ids=values(doc,blob,p['indices']).reshape(-1,3);old={k:values(doc,blob,i)[ids] for k,i in p['attributes'].items()}
    xy=old['POSITION'][:,:,:2];grid=np.rint((xy-np.array([8.18,4.38]))/.0015).astype(int)
    i0,i1,j0,j1=c['coarse_cell_bounds'];selected=((grid[:,:,0]>=i0)&(grid[:,:,0]<=i1)&(grid[:,:,1]>=j0)&(grid[:,:,1]<=j1)).all(axis=1)
    assert int(selected.sum())==c['expected_selected_parent_triangles']
    base,records=surface['recipe']();expected=json.loads(Path(c['source127_manifest']).read_text())['grain_records']
    common=[{k:g[k] for k in ('role','center','radii','height')} for g in records];assert common==expected,'Original401 RNG decisions drifted'
    groups=json.loads(Path(c['source129_manifest']).read_text())['compound_cluster_records']
    unique_grid=np.unique(grid[selected].reshape(-1,2),axis=0);ideal=unique_grid*np.array([.0015,.0015])+np.array([8.18,4.38])
    witness=surface['evaluate'](ideal,base,records,groups).astype('<f4')
    actual_xy=old['POSITION'][selected].reshape(-1,3);actual_keys=np.rint((actual_xy[:,:2]-[8.18,4.38])/.0015).astype(int)
    lookup={tuple(g):z for g,z in zip(unique_grid,witness)}
    expectedz=np.array([lookup[tuple(g)] for g in actual_keys],dtype='<f4')
    assert np.array_equal(expectedz,actual_xy[:,2]),'Analytic coarse witness mismatches exact source Z'
    weights=surface['subdivision_weights'](c['subdivisions_per_edge'])
    fine={k:np.einsum('sck,fkd->fscd',weights,a[selected].astype(float)).reshape(-1,a.shape[-1]) for k,a in old.items()}
    original_interpolated=fine['POSITION'].copy();pos=fine['POSITION'];x0=float(actual_xy[:,0].min());x1=float(actual_xy[:,0].max());y0=float(actual_xy[:,1].min());y1=float(actual_xy[:,1].max())
    distance=np.minimum.reduce((pos[:,0]-x0,x1-pos[:,0],pos[:,1]-y0,y1-pos[:,1]));blend=np.clip(distance/c['boundary_blend_width'],0,1)
    analytic=surface['evaluate'](pos[:,:2],base,records,groups)
    pos[:,2]=pos[:,2]+(analytic-pos[:,2])*blend
    # Existing parent corners remain byte-exact despite ideal-vs-FLOAT XY rounding.
    corners=(weights==1).any(axis=2).reshape(-1);corner_mask=np.tile(corners,int(selected.sum()))
    pos[corner_mask]=original_interpolated[corner_mask]
    fine['POSITION']=pos.astype('<f4');allpos=np.concatenate((old['POSITION'][~selected].reshape(-1,3),fine['POSITION']))
    alluv=np.concatenate((old['TEXCOORD_0'][~selected].reshape(-1,2),fine['TEXCOORD_0'])).astype('<f4')
    normal,_=frames(allpos,alluv);offset=int((~selected).sum())*3;n=normal[offset:]
    border_normal=fine['NORMAL'];border_normal/=np.linalg.norm(border_normal,axis=1)[:,None]
    normal_weight=np.clip(distance/.0015,0,1)[:,None];n=n*normal_weight+border_normal*(1-normal_weight);n/=np.linalg.norm(n,axis=1)[:,None]
    fine['NORMAL']=n;fine['TANGENT']=tangents(fine['POSITION'],n,fine['TEXCOORD_0'])
    merged={k:np.concatenate((a[~selected].reshape(-1,a.shape[-1]),fine[k])).astype('<f4') for k,a in old.items()}
    for k,a in merged.items():p['attributes'][k],blob=helper['append'](doc,blob,a,{2:'VEC2',3:'VEC3',4:'VEC4'}[a.shape[1]])
    p['indices'],blob=helper['append'](doc,blob,np.arange(len(merged['POSITION']),dtype='<u4'),'SCALAR','<u4',34963)
    target.mkdir();path=target/'candidate132.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    recipe=target/'recovered-recipe132.json'
    with recipe.open('x',encoding='utf-8') as f:json.dump({'original401draws_preserved':True,'records':records,'coarse_witness_exact':True,'coarse_witness_points':len(witness),'original_record_count':len(records)},f)
    newcount=len(merged['POSITION'])//3;report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':newcount,
            'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),
            'old_bin_prefix_bytes':old_bin,'selected_parent_triangles':int(selected.sum()),'outside_triangles_unchanged':int((~selected).sum()),
            'fine_triangles':len(fine['POSITION'])//3,'subdivisions_per_edge':c['subdivisions_per_edge'],'position_envelope':[x0,x1,y0,y1],
            'coarse_witness_points':len(witness),'coarse_witness_exact':True,'recipe':str(recipe),'recipe_sha256':sha(recipe),
            'boundary_blend_width':c['boundary_blend_width'],'analytic_local_not_interpolated_old_height':True,'source131_cuts_not_applied':True,
            'old_corners_preserved':True,'material_maps_unchanged':True,'latent_shape_parameters_preserved':True,
            'warning':'Fine-sampled peak may differ from prior sampled peak although shape parameters remain fixed. Mixed-resolution open surface, geometric boundary fit not watertight/manifold certificate.',
            'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('PATCH132_BUILT',path,newcount,report['sha256'],flush=True)


if __name__=='__main__':main()
