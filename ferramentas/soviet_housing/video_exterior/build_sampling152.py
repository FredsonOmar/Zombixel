"""152 matched641grid sampling pair, old resource bytes preserved in place."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment152';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('SAMPLING152_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned152output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'sampling-trial152.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior' and c['revision']=='environment152'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(T/'build_bulb81.py'));values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];triangles=runpy.run_path(str(T/'surface_whole142.py'))['triangles'];surface=runpy.run_path(str(T/'surface_sampling152.py'));old,blob=helper['read'](c['source_model']);primitive=old['meshes'][0]['primitives'][0]
    with np.load(c['source_fields'],allow_pickle=False) as f:source=f['candidate'].copy();macro=f['macro'].copy()
    original,_=triangles(source);oldpos=values(old,blob,primitive['attributes']['POSITION']);assert np.array_equal(original,oldpos);records=json.loads(Path(c['source_records']).read_text());profile=json.loads(Path(c['profile_config']).read_text());control,candidate,macro_fine,height,grain,substrate=surface['fields'](source,macro,records,c,profile);assert abs(candidate[:,:,2].astype(float)-control[:,:,2]).max()<c['max_deltaZ'];uvs={};i=np.rint((oldpos[:,:2].astype(float)-[c['tile_bounds'][0],c['tile_bounds'][2]])/.000375).astype(int)
    for key,ai in primitive['attributes'].items():
        if key.startswith('TEXCOORD_'):
            olduv=values(old,blob,ai);griduv=np.empty((321,321,2),dtype='<f4');griduv[i[:,1],i[:,0]]=olduv;assert np.array_equal(griduv[i[:,1],i[:,0]],olduv);uvs[key]=surface['subdivide'](griduv)
    target.mkdir();fields=target/'sampling-fields152.npz';np.savez_compressed(fields,source=source,control=control,candidate=candidate,macro=macro_fine,height=height,grain=grain,substrate=substrate);samples=[]
    for case,grid in [('control_subdiv151',control),('candidate152',candidate)]:
        position,ids=triangles(grid);corneruv={key:uv.reshape(-1,2)[ids].reshape(-1,2) for key,uv in uvs.items()};normal,tangent=frames(position,corneruv['TEXCOORD_0']);doc=copy.deepcopy(old);out=blob;p=doc['meshes'][0]['primitives'][0];attrs={}
        for key,array,kind in [('POSITION',position,'VEC3'),('NORMAL',normal,'VEC3'),('TANGENT',tangent,'VEC4'),*[(key,array,'VEC2') for key,array in corneruv.items()]]:attrs[key],out=helper['append'](doc,out,array,kind)
        p['attributes']=attrs;p['indices'],out=helper['append'](doc,out,np.arange(len(position),dtype='<u4'),'SCALAR','<u4',34963);doc['asset'].setdefault('extras',{})['sampling152']={'case':case,'source_model_sha256':sha(c['source_model']),'subdivision_factor':2,'analytical_reevaluation':case=='candidate152','macro_interpolated_common':True,'generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'sampling-trial152.json')};path=target/(case+'.glb')
        with path.open('xb') as f:f.write(encode(doc,out))
        samples.append({'case':case,'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'active_attributes':attrs,'old_BIN_prefix_bytes':len(blob),'old_accessor_count':len(old['accessors']),'old_bufferView_count':len(old['bufferViews']),'source_grid_anchors_exact':np.array_equal(grid[::2,::2],source)})
        del position,normal,tangent,out,doc,corneruv
    report={'samples':samples,'fields':str(fields),'fields_sha256':sha(fields),'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'generator_sha256':sha(__file__),'surface_sha256':sha(T/'surface_sampling152.py'),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'sampling-trial152.json'),'source_records_sha256':sha(c['source_records']),'new_grid':641,'reevaluation_deltaZ_range':[float((candidate[:,:,2].astype(float)-control[:,:,2]).min()),float((candidate[:,:,2].astype(float)-control[:,:,2]).max())],'old_resources_and_BIN_prefix_preserved':True,'primary_reference_sha256':c['primary_reference_sha256'],'appearance_approved':False,'engine_integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('SAMPLING152_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()