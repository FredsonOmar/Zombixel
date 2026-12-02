"""145 paired hierarchy experiment: reduced144grain with/without broad masses."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment145';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('HIERARCHY145_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned145output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'hierarchy-trial145.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in {**c['frozen_inputs'],**c['sources']}.items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface=runpy.run_path(str(Path(__file__).with_name('surface_hierarchy145.py')));triangles=runpy.run_path(str(Path(__file__).with_name('surface_whole142.py')))['triangles'];old,blob=helper['read'](c['source_model']);p=old['meshes'][0]['primitives'][0];oldpos=value(old,blob,p['attributes']['POSITION'])
    with np.load(c['source_fields'],allow_pickle=False) as f:grid=f['candidate'].copy();substrate=f['substrate'].copy()
    original,_=triangles(grid);assert np.array_equal(original,oldpos);controlZ,candidateZ,macro,a,b=surface['compose'](grid,substrate,c);control=grid.copy();candidate=grid.copy();control[:,:,2]=controlZ;candidate[:,:,2]=candidateZ;target.mkdir();np.savez_compressed(target/'hierarchy-fields145.npz',original=grid,substrate=substrate,control=control,candidate=candidate,macro=macro,first_mask=a,second_mask=b);samples=[]
    for case,positions in [('control_lowgrain145',control),('candidate145',candidate)]:
        position,_=triangles(positions);normal,tangent=frames(position,value(old,blob,p['attributes']['TEXCOORD_0']));doc=copy.deepcopy(old);out=bytearray(blob);ranges=[]
        for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
            ai=p['attributes'][key];acc=doc['accessors'][ai];view=doc['bufferViews'][acc['bufferView']];assert acc['componentType']==5126 and 'byteStride' not in view;arr=np.asarray(array,dtype='<f4');offset=view.get('byteOffset',0)+acc.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==view['byteLength'] and len(arr)==acc['count'];out[offset:offset+len(payload)]=payload
            for bound,fn in [('min',np.min),('max',np.max)]:
                if bound in acc:acc[bound]=fn(arr,axis=0).astype(float).tolist()
            ranges.append({'attribute':key,'accessor':ai,'offset':offset,'length':len(payload)})
        doc['asset'].setdefault('extras',{})['hierarchy145']={'case':case,'source_model_sha256':sha(c['source_model']),'grain_relief_gain':c['grain_gain'],'broad_masses_added':case=='candidate145','construction_layer_count_inferred':False,'generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'hierarchy-trial145.json')};path=target/(case+'.glb');delta=positions[:,:,2].astype(float)-grid[:,:,2];assert abs(delta).max()<c['max_deltaZ']
        with path.open('xb') as f:f.write(encode(doc,bytes(out)))
        samples.append({'case':case,'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'mutated_BIN_ranges':ranges,'deltaZ_range_from144':[float(delta.min()),float(delta.max())],'peak':float(positions[:,:,2].max()),'changed_grid_vertices':int(np.count_nonzero(delta)),'changed_position_corners':int(np.count_nonzero(position[:,2]!=oldpos[:,2])),'BIN_length_unchanged':len(out)==len(blob)})
    report={'samples':samples,'generator_sha256':sha(__file__),'surface_sha256':sha(Path(__file__).with_name('surface_hierarchy145.py')),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'hierarchy-trial145.json'),'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'source_grain_records':c['source_grain_records'],'source_grain_records_sha256':sha(c['source_grain_records']),'grain_record_count':len(json.loads(Path(c['source_grain_records']).read_text())),'effective_grain_amplitude_scaled_despite_source_records_unchanged':c['grain_gain'],'fields':str(target/'hierarchy-fields145.npz'),'fields_sha256':sha(target/'hierarchy-fields145.npz'),'macro_height_range':[float(macro.min()),float(macro.max())],'same_pair_fine_relief_materials_maps_XY_UVs_indices':True,'baseline144_AB_is_compound_change_pair_AB_is_macro_only':True,'no143closing_or_reference_pixel_input':True,'engine_integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('HIERARCHY145_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
