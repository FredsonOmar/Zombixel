"""149 matched fine-relief control and irregular compound body; staging only."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment149';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('COMPOUND149_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned149output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'compound-trial149.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior' and c['revision']=='environment149'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];triangles=runpy.run_path(str(T/'surface_whole142.py'))['triangles'];compose=runpy.run_path(str(T/'surface_compound149.py'))['compose'];old,blob=rd(c['source_model']);p=old['meshes'][0]['primitives'][0];oldpos=values(old,blob,p['attributes']['POSITION'])
    with np.load(c['source_fields'],allow_pickle=False) as f:original=f['candidate'].copy();substrate=f['substrate'].copy()
    positions,_=triangles(original);assert np.array_equal(positions,oldpos);control,candidate,macro,patches,weights=compose(original,substrate,c);target.mkdir();fields=target/'compound-fields149.npz';np.savez_compressed(fields,original=original,substrate=substrate,control=control,candidate=candidate,macro=macro,patches=patches,weights=weights);samples=[]
    for case,grid in [('control_lowgrain149',control),('candidate149',candidate)]:
        position,_=triangles(grid);normal,tangent=frames(position,values(old,blob,p['attributes']['TEXCOORD_0']));doc=copy.deepcopy(old);out=bytearray(blob);ranges=[]
        for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
            ai=p['attributes'][key];acc=doc['accessors'][ai];v=doc['bufferViews'][acc['bufferView']];assert acc['componentType']==5126 and 'byteStride' not in v;arr=np.asarray(array,dtype='<f4');offset=v.get('byteOffset',0)+acc.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==v['byteLength'] and len(arr)==acc['count'];out[offset:offset+len(payload)]=payload
            for bound,fn in [('min',np.min),('max',np.max)]:
                if bound in acc:acc[bound]=fn(arr,axis=0).astype(float).tolist()
            ranges.append({'attribute':key,'accessor':ai,'offset':offset,'length':len(payload)})
        delta=grid[:,:,2].astype(float)-original[:,:,2];assert abs(delta).max()<c['max_deltaZ_from144'];doc['asset'].setdefault('extras',{})['compound149']={'case':case,'source_model_sha256':sha(c['source_model']),'grain_gain':c['grain_gain'],'irregular_bodies_added':case=='candidate149','primary_reference_sha256':c['primary_reference_sha256'],'no_inferred_hidden_back':True,'generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'compound-trial149.json')};path=target/(case+'.glb')
        with path.open('xb') as f:f.write(encode(doc,bytes(out)))
        samples.append({'case':case,'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'mutated_BIN_ranges':ranges,'deltaZ_range_from144':[float(delta.min()),float(delta.max())],'peak':float(grid[:,:,2].max()),'changed_grid_vertices':int(np.count_nonzero(delta)),'changed_position_corners':int(np.count_nonzero(position[:,2]!=oldpos[:,2]))})
    report={'samples':samples,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'generator_sha256':sha(__file__),'surface_sha256':sha(T/'surface_compound149.py'),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'compound-trial149.json'),'fields':str(fields),'fields_sha256':sha(fields),'macro_range':[float(macro.min()),float(macro.max())],'same_pair_fine_relief_material_XY_UVs_indices':True,'comparison144_to149_is_compound':True,'patch_recipe_count':len(c['patch_polygons']),'patch_count_not_physical_layers_or_visible_objects':True,'primary_reference_sha256':c['primary_reference_sha256'],'engine_integrated':False,'appearance_approved':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('COMPOUND149_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
