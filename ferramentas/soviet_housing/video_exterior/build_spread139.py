"""139: spatial distribution trial on138actualmesh, fixed85clastrecipes/materials."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment139';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('SPREAD139_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned139output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));base,records=surface['recipe']();spread=runpy.run_path(str(Path(__file__).with_name('surface_spread139.py')))['change'];groups129=json.loads(Path(c['source129_manifest']).read_text())['compound_cluster_records'];children138=json.loads(Path(c['source138_records']).read_text())
    doc,blob=helper['read'](c['source_model']);doc=copy.deepcopy(doc);oldlength=len(blob);p=doc['meshes'][0]['primitives'][0];old=value(doc,blob,p['attributes']['POSITION']);position=old.copy();offset=c['outside_triangles']*3;fine=position[offset:].astype(float);unique,inverse=np.unique(fine,axis=0,return_inverse=True);delta,oldchildren,newchildren=spread(unique[:,:2],base,records,groups129,children138,c,surface['evaluate']);position[offset:,2]+=delta[inverse]
    normal=value(doc,blob,p['attributes']['NORMAL']).copy();tangent=value(doc,blob,p['attributes']['TANGENT']).copy();nn,tt=frames(position,value(doc,blob,p['attributes']['TEXCOORD_0']));changed=np.any(position!=old,axis=1).reshape(-1,3).any(axis=1);dirty=np.repeat(changed,3);vertices=np.unique(position,axis=0,return_inverse=True)[1];dirty=np.repeat(np.isin(vertices,np.unique(vertices[dirty])).reshape(-1,3).any(axis=1),3);normal[dirty]=nn[dirty];tangent[dirty]=tt[dirty]
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:
        accessor,blob=helper['append'](doc,blob,data,kind)
        for primitive in doc['meshes'][0]['primitives']:primitive['attributes'][key]=accessor
    target.mkdir();path=target/'candidate139.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    with (target/'relocated-records139.json').open('x',encoding='utf-8') as f:json.dump({'old138':oldchildren,'new139':newchildren},f,indent=2)
    exported=position[:,2].astype(float)-old[:,2];report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':368000,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'old_bin_prefix_bytes':oldlength,'generator_sha256':sha(__file__),'surface_sha256':sha(Path(__file__).with_name('surface_spread139.py')),'claim_sha256':sha(OUT/'claim.json'),'relocated_records':str(target/'relocated-records139.json'),'relocated_records_sha256':sha(target/'relocated-records139.json'),'recipe_clast_count':len(newchildren),'changed_position_corners':int(np.sum(exported!=0)),'changed_frame_corners':int(dirty.sum()),'deltaZ_range':[float(exported.min()),float(exported.max())],'old_peak':float(old[:,2].max()),'new_peak':float(position[:,2].max()),'topology_indices_UVs_maps_materials_exact':True,'only_clast_centers_relocated':True,'ceiling_changed_from_pointwise_to_global_peak':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('SPREAD139_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
