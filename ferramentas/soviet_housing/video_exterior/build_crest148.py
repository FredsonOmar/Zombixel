"""148 isolated interrupted-crest sample; fresh owned output only."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment148';T=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('CREST148_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned148output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'crest-trial148.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior' and c['revision']=='environment148'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];triangles=runpy.run_path(str(T/'surface_whole142.py'))['triangles'];compose=runpy.run_path(str(T/'surface_crest148.py'))['compose']
    old,blob=rd(c['source_model']);p=old['meshes'][0]['primitives'][0];oldpos=values(old,blob,p['attributes']['POSITION'])
    with np.load(c['source_fields'],allow_pickle=False) as f:wide=f['source'].copy();narrow=f['candidate'].copy()
    original_corners,_=triangles(narrow);assert np.array_equal(original_corners,oldpos)
    candidate,gate,field,boundary=compose(wide,narrow,c);position,_=triangles(candidate);delta=candidate[:,:,2].astype(float)-narrow[:,:,2];assert abs(delta).max()<c['max_deltaZ'];assert candidate[:,:,2].max()==narrow[:,:,2].max()
    normal,tangent=frames(position,values(old,blob,p['attributes']['TEXCOORD_0']));doc=copy.deepcopy(old);out=bytearray(blob);ranges=[]
    for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
        ai=p['attributes'][key];acc=doc['accessors'][ai];view=doc['bufferViews'][acc['bufferView']];assert acc['componentType']==5126 and 'byteStride' not in view;arr=np.asarray(array,dtype='<f4');offset=view.get('byteOffset',0)+acc.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==view['byteLength'] and len(arr)==acc['count'];out[offset:offset+len(payload)]=payload
        for bound,fn in [('min',np.min),('max',np.max)]:
            if bound in acc:acc[bound]=fn(arr,axis=0).astype(float).tolist()
        ranges.append({'attribute':key,'accessor':ai,'offset':offset,'length':len(payload)})
    doc['asset'].setdefault('extras',{})['crest148']={'case':'candidate148','source_model_sha256':sha(c['source_model']),'gate_seed':c['seed'],'nominal_ledge_heights_unchanged':True,'wide146_profile_in_interrupted_sections':True,'actual_local_support_changed':True,'no_undercut_or_hidden_back':True,'generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'crest-trial148.json')}
    target.mkdir();path=target/'candidate148.glb'
    with path.open('xb') as f:f.write(encode(doc,bytes(out)))
    fields=target/'crest-fields148.npz';np.savez_compressed(fields,candidate=candidate,narrow=narrow,wide=wide,gate=gate,gate_field=field,boundary=boundary)
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'mutated_BIN_ranges':ranges,'deltaZ_range_from147':[float(delta.min()),float(delta.max())],'source_peak':float(narrow[:,:,2].max()),'peak':float(candidate[:,:,2].max()),'changed_grid_vertices':int(np.count_nonzero(delta)),'changed_position_corners':int(np.count_nonzero(position[:,2]!=oldpos[:,2])),'boundary_samples':int(boundary.sum()),'wide_profile_boundary_samples':int(np.count_nonzero(boundary&(gate==0))),'narrow_profile_boundary_samples':int(np.count_nonzero(boundary&(gate==1))),'mixed_profile_boundary_samples':int(np.count_nonzero(boundary&(gate>0)&(gate<1))),'counts_are_XY_samples_not_visible_crest_sections':True,'fields':str(fields),'fields_sha256':sha(fields),'generator_sha256':sha(__file__),'surface_sha256':sha(T/'surface_crest148.py'),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'crest-trial148.json'),'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'same_XY_UVs_indices_materials_maps':True,'no_reference_pixels_as_texture_or_height':True,'engine_integrated':False,'appearance_approved':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('CREST148_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
