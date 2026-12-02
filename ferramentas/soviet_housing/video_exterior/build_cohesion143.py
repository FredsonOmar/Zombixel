"""143 modify only active POSITION.Z/NORMAL/TANGENT in a copy of142 BIN."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment143';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('COHESION143_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned143output required')
    c=json.loads((OUT/'claim.json').read_text());cfg=json.loads((OUT/'cohesion-trial143.json').read_text());c.update(cfg);assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in {**c['frozen_inputs'],**c['sources']}.items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface=runpy.run_path(str(Path(__file__).with_name('surface_cohesion143.py')));triangles=runpy.run_path(str(Path(__file__).with_name('surface_whole142.py')))['triangles'];old,blob=helper['read'](c['source_model']);doc=copy.deepcopy(old);p=doc['meshes'][0]['primitives'][0];oldpos=value(old,blob,p['attributes']['POSITION']);rows=json.loads(Path(c['source_grain_records']).read_text())
    with np.load(c['source_fields'],allow_pickle=False) as f:grid=f['candidate'].copy();substrate=f['substrate'].copy();oldgrain=f['grain'].copy()
    original,_=triangles(grid);assert np.array_equal(original,oldpos);weight,protected,grain=surface['cap_protection'](grid[:,:,:2],rows,substrate,c);assert np.array_equal(grain.astype('<f4'),oldgrain);height,closed=surface['change'](grid[:,:,2],weight,c);newgrid=grid.copy();newgrid[:,:,2]=height;position,_=triangles(newgrid);normal,tangent=frames(position,value(old,blob,p['attributes']['TEXCOORD_0']));out=bytearray(blob);ranges=[]
    for key,array in [('POSITION',position),('NORMAL',normal),('TANGENT',tangent)]:
        ai=p['attributes'][key];a=doc['accessors'][ai];v=doc['bufferViews'][a['bufferView']];assert a['componentType']==5126 and 'byteStride' not in v;arr=np.asarray(array,dtype='<f4');offset=v.get('byteOffset',0)+a.get('byteOffset',0);payload=arr.tobytes();assert len(payload)==v['byteLength'];assert len(arr)==a['count'];out[offset:offset+len(payload)]=payload
        for bound,fn in [('min',np.min),('max',np.max)]:
            if bound in a:a[bound]=fn(arr,axis=0).astype(float).tolist()
        ranges.append({'attribute':key,'accessor':ai,'offset':offset,'length':len(payload)})
    assert 'cohesion143' not in doc['asset'].get('extras',{});doc['asset'].setdefault('extras',{})['cohesion143']={'source_model_sha256':sha(c['source_model']),'kind':'Targetednarrowvalleyfill;exposedtoppositionspreserved;notnewgrainsorPBRmaps','generator_sha256':sha(__file__),'trial_sha256':sha(OUT/'cohesion-trial143.json')};delta=height.astype(float)-grid[:,:,2];assert delta.min()>=0 and delta.max()<c['max_deltaZ'];assert np.array_equal(height[protected],grid[:,:,2][protected]);assert height.max()==grid[:,:,2].max();target.mkdir();path=target/'candidate143.glb'
    with path.open('xb') as f:f.write(encode(doc,bytes(out)))
    np.savez_compressed(target/'cohesion-fields143.npz',original=grid,candidate=newgrid,protected=protected,weight=weight.astype('<f4'),closed=closed,grain=grain.astype('<f4'))
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'generator_sha256':sha(__file__),'surface_sha256':sha(Path(__file__).with_name('surface_cohesion143.py')),'claim_sha256':sha(OUT/'claim.json'),'trial_config_sha256':sha(OUT/'cohesion-trial143.json'),'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'mutated_BIN_ranges':ranges,'BIN_length_unchanged':len(out)==len(blob),'only_active_PNT_bytes_changed':True,'fields':str(target/'cohesion-fields143.npz'),'fields_sha256':sha(target/'cohesion-fields143.npz'),'protected_grid_vertices':int(protected.sum()),'changed_grid_vertices':int(np.count_nonzero(delta)),'changed_position_corners':int(np.count_nonzero(position[:,2]!=oldpos[:,2])),'deltaZ_range':[float(delta.min()),float(delta.max())],'old_peak':float(grid[:,:,2].max()),'new_peak':float(height.max()),'grain_recipes_unchanged_count':len(rows),'source_geometry_and_material_names_intentionally_preserved':True,'same_maps_materials_UVs_indices_XY':True,'numerical_boundary_condition':'edgereplicationforthefinitefilterstencil;maychangeZatsampleedge;notunseenwallconstruction','geometry_not_engine_integrated':True}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('COHESION143_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
