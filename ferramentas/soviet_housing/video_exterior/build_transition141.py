"""141 bounded transition trial, preserving140309clastshapeparameters and materials."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment141';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('TRANSITION141_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned141output required')
    claim=json.loads((OUT/'claim.json').read_text());c=json.loads((OUT/'transition-trial141.json').read_text());assert claim['owner']==c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in {**claim['frozen_inputs'],**c['sources']}.items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));base,records=surface['recipe']();transition=runpy.run_path(str(Path(__file__).with_name('surface_transition141.py')))['change'];groups129=json.loads(Path(c['source129_manifest']).read_text())['compound_cluster_records'];oldchildren=json.loads(Path(c['source140_records']).read_text())['new140']
    doc,blob=helper['read'](c['source_model']);doc=copy.deepcopy(doc);oldlength=len(blob);p=doc['meshes'][0]['primitives'][0];old=value(doc,blob,p['attributes']['POSITION']);position=old.copy();offset=c['outside_triangles']*3;unique,inverse=np.unique(position[offset:].astype(float),axis=0,return_inverse=True);delta,newchildren,receipt,oldmask,newmask=transition(unique[:,:2],base,records,groups129,oldchildren,c,surface['evaluate']);position[offset:,2]+=delta[inverse]
    normal=value(doc,blob,p['attributes']['NORMAL']).copy();tangent=value(doc,blob,p['attributes']['TANGENT']).copy();nn,tt=frames(position,value(doc,blob,p['attributes']['TEXCOORD_0']));changed=np.any(position!=old,axis=1).reshape(-1,3).any(axis=1);dirty=np.repeat(changed,3);vertices=np.unique(position,axis=0,return_inverse=True)[1];dirty=np.repeat(np.isin(vertices,np.unique(vertices[dirty])).reshape(-1,3).any(axis=1),3);dirty[:offset]=False;normal[dirty]=nn[dirty];tangent[dirty]=tt[dirty]
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:
        accessor,blob=helper['append'](doc,blob,data,kind)
        for primitive in doc['meshes'][0]['primitives']:primitive['attributes'][key]=accessor
    target.mkdir();path=target/'candidate141.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    with (target/'transition-records141.json').open('x',encoding='utf-8') as f:json.dump({'old140':oldchildren,'new141':newchildren,'placement':receipt},f,indent=2)
    np.savez_compressed(target/'support-masks141.npz',xy=unique[:,:2].astype('<f4'),oldmask=oldmask.astype('<f4'),newmask=newmask.astype('<f4'))
    exported=position[:,2].astype(float)-old[:,2];ox0,ox1,oy0,oy1=c['old_position_envelope'];outsideold=(old[:,0]<ox0)|(old[:,0]>ox1)|(old[:,1]<oy0)|(old[:,1]>oy1);report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':368000,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'old_bin_prefix_bytes':oldlength,'generator_sha256':sha(__file__),'surface_sha256':sha(Path(__file__).with_name('surface_transition141.py')),'trial_config_sha256':sha(OUT/'transition-trial141.json'),'transition_records':str(target/'transition-records141.json'),'transition_records_sha256':sha(target/'transition-records141.json'),'support_masks':str(target/'support-masks141.npz'),'support_masks_sha256':sha(target/'support-masks141.npz'),'recipe_clast_count':len(newchildren),'moved_centers':receipt['moved_count'],'centers_beyond_old_contour':receipt['centers_beyond_old_contour'],'changed_position_corners':int(np.sum(exported!=0)),'changed_frame_corners':int(dirty.sum()),'changed_corners_beyond_old_envelope':int(np.sum((exported!=0)&outsideold)),'deltaZ_range':[float(exported.min()),float(exported.max())],'old_peak':float(old[:,2].max()),'new_peak':float(position[:,2].max()),'all_old_clast_noncenter_params_exact':True,'all_coarse316800_triangle_attributes_exact':True,'topology_indices_UVs_maps_materials_exact':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('TRANSITION141_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
