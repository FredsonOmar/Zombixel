"""151 height restoration on frozen150small grains and149bodies, staging only."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment151';T=Path(__file__).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('HEIGHT151_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned151output required')
    c=json.loads((OUT/'claim.json').read_text());c.update(json.loads((OUT/'height-trial151.json').read_text()));assert c['owner']=='soviet-housing-conversation-video-exterior' and c['revision']=='environment151'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    rd=runpy.run_path(str(T/'build_bulb81.py'))['read'];values=runpy.run_path(str(T/'build_patch127.py'))['values'];encode=runpy.run_path(str(T/'build_inward95.py'))['encode'];frames=runpy.run_path(str(T/'build_patch128.py'))['frames'];triangles=runpy.run_path(str(T/'surface_whole142.py'))['triangles'];surface=runpy.run_path(str(T/'surface_height151.py'));old,blob=rd(c['source_model']);p=old['meshes'][0]['primitives'][0];oldpos=values(old,blob,p['attributes']['POSITION'])
    with np.load(c['source_fields'],allow_pickle=False) as f:source=f['candidate'].copy();original=f['candidate'].copy();substrate=f['substrate'].copy();macro=f['macro'].copy()
    corners,_=triangles(source);assert np.array_equal(corners,oldpos);parents=json.loads(Path(c['source_records']).read_text());rows=surface['recipes'](parents,c);profile=json.loads(Path(c['profile_config']).read_text());candidate,height,grain=surface['compose'](original,substrate,macro,rows,c,profile);position,_=triangles(candidate);delta=candidate[:,:,2].astype(float)-source[:,:,2];assert abs(delta).max()<c['max_deltaZ'];normal,tangent=frames(position,values(old,blob,p['attributes']['TEXCOORD_0']));doc=copy.deepcopy(old);out=bytearray(blob);ranges=[]
    for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
        ai=p['attributes'][key];acc=doc['accessors'][ai];v=doc['bufferViews'][acc['bufferView']];assert acc['componentType']==5126 and 'byteStride' not in v;arr=np.asarray(array,dtype='<f4');offset=v.get('byteOffset',0)+acc.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==v['byteLength'] and len(arr)==acc['count'];out[offset:offset+len(payload)]=payload
        for bound,fn in [('min',np.min),('max',np.max)]:
            if bound in acc:acc[bound]=fn(arr,axis=0).astype(float).tolist()
        ranges.append({'attribute':key,'accessor':ai,'offset':offset,'length':len(payload)})
    doc['asset'].setdefault('extras',{})['height151']={'source_model_sha256':sha(c['source_model']),'radius_scale_from_parent':c['radius_scale'],'height_scale_from_parent':c['height_scale'],'only_height_changed_from150':True,'nominal_area_conserved_not_visible_coverage':True,'macro149_preserved':True,'primary_reference_sha256':c['primary_reference_sha256'],'generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'height-trial151.json')};target.mkdir();path=target/'candidate151.glb'
    with path.open('xb') as f:f.write(encode(doc,bytes(out)))
    fields=target/'height-fields151.npz';np.savez_compressed(fields,candidate=candidate,source=source,substrate=substrate,macro=macro,height=height,grain=grain);records=target/'grain-records151.json'
    with records.open('x',encoding='utf-8') as f:json.dump(rows,f,separators=(',',':'))
    radii=np.array([row['radii'] for row in rows]);report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'mutated_BIN_ranges':ranges,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'deltaZ_range_from150':[float(delta.min()),float(delta.max())],'peak':float(candidate[:,:,2].max()),'changed_grid_vertices':int(np.count_nonzero(delta)),'changed_position_corners':int(np.count_nonzero(position[:,2]!=oldpos[:,2])),'fields':str(fields),'fields_sha256':sha(fields),'records':str(records),'records_sha256':sha(records),'source_child_recipe_count':len(parents),'child_recipe_count':len(rows),'short_diameter_cells_quantiles':np.quantile(2*radii.min(axis=1)/c['grid_step'],[0,.1,.5,1]).tolist(),'generator_sha256':sha(__file__),'surface_sha256':sha(T/'surface_height151.py'),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'height-trial151.json'),'same_macro_substrate_XY_UVs_indices_materials_maps':True,'physical_scale_not_measured':True,'appearance_approved':False,'engine_integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('HEIGHT151_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
