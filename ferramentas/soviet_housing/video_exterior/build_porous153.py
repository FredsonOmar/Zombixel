"""153 porous connected coating study; retain original151 and chosen variants."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment153';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('POROUS153_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned153output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'porous-trial153.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior' and c['revision']=='environment153'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];triangles=runpy.run_path(str(T/'surface_whole142.py'))['triangles'];surface=runpy.run_path(str(T/'surface_porous153.py'));old,blob=rd(c['source_model']);primitive=old['meshes'][0]['primitives'][0]
    with np.load(c['source_fields'],allow_pickle=False) as f:source=f['candidate'].copy();substrate=f['substrate'].copy();macro=f['macro'].copy();height=f['height'].copy()
    original,_=triangles(source);oldpos=values(old,blob,primitive['attributes']['POSITION']);assert np.array_equal(original,oldpos);rows=surface['recipes'](c);candidate,pores,fine,boundary=surface['compose'](source,substrate,macro,height,rows,c);delta=candidate[:,:,2].astype(float)-source[:,:,2];assert abs(delta).max()<c['max_deltaZ'];assert delta.max()<=0;position,_=triangles(candidate);normal,tangent=frames(position,values(old,blob,primitive['attributes']['TEXCOORD_0']));doc=copy.deepcopy(old);out=bytearray(blob);ranges=[]
    for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
        ai=primitive['attributes'][key];acc=doc['accessors'][ai];view=doc['bufferViews'][acc['bufferView']];assert acc['componentType']==5126 and 'byteStride' not in view;arr=np.asarray(array,dtype='<f4');offset=view.get('byteOffset',0)+acc.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==view['byteLength'];out[offset:offset+len(payload)]=payload
        for bound,fn in [('min',np.min),('max',np.max)]:
            if bound in acc:acc[bound]=fn(arr,axis=0).astype(float).tolist()
        ranges.append({'attribute':key,'offset':offset,'length':len(payload),'accessor':ai})
    doc['asset'].setdefault('extras',{})['porous153']={'source_model_sha256':sha(c['source_model']),'primary_reference_sha256':c['primary_reference_sha256'],'connected_macro_preserved':True,'raised_grain_gain':c['raised_grain_gain'],'geometric_negative_pores':True,'pore_recipe_count':len(rows),'generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'porous-trial153.json')};target.mkdir();path=target/'candidate153.glb'
    with path.open('xb') as f:f.write(encode(doc,bytes(out)))
    fields=target/'porous-fields153.npz';np.savez_compressed(fields,source=source,candidate=candidate,substrate=substrate,macro=macro,height=height,pores=pores,fine=fine,boundary=boundary);records=target/'pore-records153.json'
    with records.open('x',encoding='utf-8') as f:json.dump(rows,f,separators=(',',':'))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'mutated_BIN_ranges':ranges,'fields':str(fields),'fields_sha256':sha(fields),'records':str(records),'records_sha256':sha(records),'generator_sha256':sha(__file__),'surface_sha256':sha(T/'surface_porous153.py'),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'porous-trial153.json'),'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'deltaZ_range':[float(delta.min()),float(delta.max())],'changed_grid_vertices':int(np.count_nonzero(delta)),'grid_samples_with_pore_contribution':int(np.count_nonzero(pores)),'max_pore_depth_sampled':float(pores.max()),'nominal_recipe_count_not_visible_pores':len(rows),'same_macro_substrate_XY_UVs_indices_materials':True,'appearance_approved':False,'engine_integrated':False,'reference_pixels_used_as_texture_or_height':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('POROUS153_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
