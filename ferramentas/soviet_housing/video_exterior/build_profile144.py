"""144 shape profiles only; preserve142 recipe/material/UV/indices, replace PNT."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment144';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('PROFILE144_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned144output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'profile-trial144.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in {**c['frozen_inputs'],**c['sources']}.items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface=runpy.run_path(str(Path(__file__).with_name('surface_profile144.py')));triangles=runpy.run_path(str(Path(__file__).with_name('surface_whole142.py')))['triangles'];old,blob=helper['read'](c['source_model']);doc=copy.deepcopy(old);p=doc['meshes'][0]['primitives'][0];oldpos=value(old,blob,p['attributes']['POSITION']);rows=json.loads(Path(c['source_grain_records']).read_text())
    with np.load(c['source_fields'],allow_pickle=False) as f:grid=f['candidate'].copy();oldsubstrate=f['substrate'].copy()
    original,_=triangles(grid);assert np.array_equal(original,oldpos);height,grain,substrate=surface['field'](grid[:,:,:2],rows,c);assert np.array_equal(substrate,oldsubstrate);candidate=grid.copy();candidate[:,:,2]=height;position,_=triangles(candidate);normal,tangent=frames(position,value(old,blob,p['attributes']['TEXCOORD_0']));out=bytearray(blob);ranges=[]
    for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
        ai=p['attributes'][key];a=doc['accessors'][ai];v=doc['bufferViews'][a['bufferView']];assert a['componentType']==5126 and 'byteStride' not in v;arr=np.asarray(array,dtype='<f4');offset=v.get('byteOffset',0)+a.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==v['byteLength'] and len(arr)==a['count'];out[offset:offset+len(payload)]=payload
        for bound,fn in [('min',np.min),('max',np.max)]:
            if bound in a:a[bound]=fn(arr,axis=0).astype(float).tolist()
        ranges.append({'attribute':key,'accessor':ai,'offset':offset,'length':len(payload)})
    doc['asset'].setdefault('extras',{})['profile144']={'source_model_sha256':sha(c['source_model']),'kind':'Roundedcontoursandcurvedtops;unchanged5866recipesandPBR;not143valleyclosing','generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'profile-trial144.json')};delta=height.astype(float)-grid[:,:,2];assert abs(delta).max()<c['max_deltaZ'];target.mkdir();path=target/'candidate144.glb'
    with path.open('xb') as f:f.write(encode(doc,bytes(out)))
    np.savez_compressed(target/'profile-fields144.npz',original=grid,candidate=candidate,grain=grain,substrate=substrate)
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'generator_sha256':sha(__file__),'surface_sha256':sha(Path(__file__).with_name('surface_profile144.py')),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'profile-trial144.json'),'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'mutated_BIN_ranges':ranges,'BIN_length_unchanged':len(out)==len(blob),'fields':str(target/'profile-fields144.npz'),'fields_sha256':sha(target/'profile-fields144.npz'),'grain_records_source':c['source_grain_records'],'grain_records_sha256':sha(c['source_grain_records']),'grain_record_count':len(rows),'changed_grid_vertices':int(np.count_nonzero(delta)),'changed_position_corners':int(np.count_nonzero(position[:,2]!=oldpos[:,2])),'deltaZ_range':[float(delta.min()),float(delta.max())],'old_peak':float(grid[:,:,2].max()),'new_peak':float(height.max()),'same_substrate_XY_UVs_indices_material_maps':True,'nominal_records_unchanged_not_actual_footprint_or_top_height':True,'source_geometry_and_material_names_intentionally_preserved':True,'143_closing_not_used':True,'engine_integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('PROFILE144_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
