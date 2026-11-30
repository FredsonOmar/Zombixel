"""137 face fragmentation staging; preserve134 material/topology and132 rims."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment137';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('FACES137_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned137output required')
    claim=json.loads((OUT/'claim.json').read_text());c=json.loads((OUT/'face-trial137.json').read_text());assert claim['owner']==c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in {**claim['frozen_inputs'],**c['sources']}.items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];_,records=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')))['recipe']();evaluate=runpy.run_path(str(Path(__file__).with_name('surface_faces137.py')))['evaluate']
    doc,blob=helper['read'](claim['source134_model']);doc=copy.deepcopy(doc);oldlength=len(blob);p=doc['meshes'][0]['primitives'][0];old=value(doc,blob,p['attributes']['POSITION']);position=old.copy();offset=c['outside_triangles']*3
    fine=position[offset:].astype(float);unique,inverse=np.unique(fine,axis=0,return_inverse=True);delta,receipt=evaluate(unique,records,c);position[offset:,2]+=(delta[inverse]*c['height_gain'])
    normal=value(doc,blob,p['attributes']['NORMAL']).copy();tangent=value(doc,blob,p['attributes']['TANGENT']).copy();nn,tt=frames(position,value(doc,blob,p['attributes']['TEXCOORD_0']));change=np.any(position!=old,axis=1).reshape(-1,3).any(axis=1);dirty=np.repeat(change,3)
    # Include one triangle-ring of positions so boundary frames are updated coherently.
    keys=position[dirty];vertices=np.unique(position,axis=0,return_inverse=True)[1];selected=np.unique(vertices[dirty]);dirty=np.repeat(np.isin(vertices,selected).reshape(-1,3).any(axis=1),3)
    normal[dirty]=nn[dirty];tangent[dirty]=tt[dirty]
    for key,data,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4')]:
        accessor,blob=helper['append'](doc,blob,data,kind)
        for primitive in doc['meshes'][0]['primitives']:primitive['attributes'][key]=accessor
    target.mkdir();path=target/'candidate137.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    with (target/'grain-records137.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    exported=position[:,2].astype(float)-old[:,2];report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':368000,'source_model':claim['source134_model'],'source_sha256':sha(claim['source134_model']),'old_bin_prefix_bytes':oldlength,'generator_sha256':sha(__file__),'surface_sha256':sha(Path(__file__).with_name('surface_faces137.py')),'trial_config_sha256':sha(OUT/'face-trial137.json'),'grain_records':str(target/'grain-records137.json'),'grain_records_sha256':sha(target/'grain-records137.json'),'generated_grain_count':sum(x['generated_grain_count'] for x in receipt),'changed_position_corners':int(np.sum(exported!=0)),'changed_frame_corners':int(dirty.sum()),'deltaZ_range':[float(exported.min()),float(exported.max())],'topology_indices_UVs_all_maps_materials_exact':True,'rims_unchanged_by_design':True,'intermediate_actual_geometry_not_normal_only':True,'fine_normal134_retained_not_double_same_field':True,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('FACES137_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
