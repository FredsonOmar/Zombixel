"""142 fresh compact whole-sample pair, preserving all predecessor files in place."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment142';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def image_bytes(doc,blob,index):
    im=doc['images'][index];v=doc['bufferViews'][im['bufferView']];return blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]


def material_document(source,blob,normal_png):
    mat=copy.deepcopy(source['materials'][1]);assert mat['name']=='first_window_granules134_plaster';history=mat.pop('extras',{});mat['name']='whole142_shared_plaster_finish';mat['extras']={'scope':'Common142finishforbothcases;originalalbedo/roughnesspayloadsandPBRscalars,whole1024normalcomposedfromraw134fieldand122normalwithoutlocalfade. Geometrycontrolisresampled140,notoldrenderpixel-equivalent.','source_material_name':'first_window_granules134_plaster','source_metadata_historical':history,'visual_approval':'pending'};doc={'asset':{'version':'2.0','generator':'Local procedural whole-sample study142'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'whole142','mesh':0}],'meshes':[],'buffers':[{'byteLength':0}],'bufferViews':[],'accessors':[],'materials':[mat],'images':[],'textures':[],'samplers':[]};out=b'';provenance=[]
    def add(payload,name,mime,sampler):
        nonlocal out
        out+=b'\0'*(-len(out)%4);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(out),'byteLength':len(payload)});out+=payload;image=len(doc['images']);doc['images'].append({'name':name,'mimeType':mime,'bufferView':view});si=len(doc['samplers']);doc['samplers'].append(copy.deepcopy(sampler));ti=len(doc['textures']);doc['textures'].append({'name':name,'source':image,'sampler':si});return ti
    for slot in ['metallicRoughnessTexture','baseColorTexture']:
        ti=mat['pbrMetallicRoughness'][slot]['index'];texture=source['textures'][ti];im=source['images'][texture['source']];payload=image_bytes(source,blob,texture['source']);new=add(payload,im.get('name',slot),im['mimeType'],source['samplers'][texture['sampler']]);mat['pbrMetallicRoughness'][slot]['index']=new;provenance.append({'slot':slot,'source_image':texture['source'],'payload_sha256':hashlib.sha256(payload).hexdigest()})
    sampler=source['samplers'][source['textures'][mat['normalTexture']['index']]['sampler']];mat['normalTexture']['index']=add(normal_png,'whole142_composed_polarity122_fine','image/png',sampler);return doc,out,provenance


def main():
    target=Path(os.environ.get('WHOLE142_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned142output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));value=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];frames=runpy.run_path(str(Path(__file__).with_name('build_patch128.py')))['frames'];surface=runpy.run_path(str(Path(__file__).with_name('surface_whole142.py')));original=runpy.run_path(str(Path(__file__).with_name('surface_local132.py')));base,_=original['recipe']();source,blob=helper['read'](c['source_model']);p=source['meshes'][0]['primitives'][0];sourcepos=value(source,blob,p['attributes']['POSITION']);flatids=np.concatenate([value(source,blob,row['indices']).reshape(-1) for row in source['meshes'][0]['primitives']]);assert np.array_equal(flatids,np.arange(len(sourcepos)));control,control_receipt,source_ids=surface['control_grid'](sourcepos,c);prototypes=json.loads(Path(c['source140_records']).read_text())['new140'];rows,grain_receipt=surface['grain_recipe'](prototypes,c);z,grain,substrate=surface['candidate_grid'](control[:,:,:2],base,rows,c);candidate=control.copy();candidate[:,:,2]=z
    normal_ti=source['materials'][0]['normalTexture']['index'];normal_bytes=image_bytes(source,blob,source['textures'][normal_ti]['source']);normal_png,fine_height,finish=runpy.run_path(str(Path(__file__).with_name('finish_whole142.py')))['create'](normal_bytes,c['tile_bounds']);common_doc,common_blob,texture_provenance=material_document(source,blob,normal_png);del blob,sourcepos,source
    target.mkdir();(target/'normal-whole142.png').open('xb').write(normal_png);np.save(target/'fine-height142.npy',fine_height,allow_pickle=False);np.savez_compressed(target/'fields142.npz',control=control,candidate=candidate,grain=grain,substrate=substrate,control_source_triangle_ids=source_ids)
    with (target/'grain-records142.json').open('x',encoding='utf-8') as f:json.dump(rows,f,indent=2)
    samples=[]
    for case,positions in [('control140_shape',control),('candidate142',candidate)]:
        position,indices=surface['triangles'](positions);uv=(position[:,:2].astype(float)*.5).astype('<f4');normal,tangent=frames(position,uv);x0,x1,y0,y1=c['tile_bounds'];uv2=np.column_stack(((position[:,0].astype(float)-6)/3,(5.95-position[:,1].astype(float))/2.7));uv3=np.column_stack(((position[:,0].astype(float)-x0)/(x1-x0),(position[:,1].astype(float)-y0)/(y1-y0)));data={'POSITION':position,'NORMAL':normal,'TANGENT':tangent,'TEXCOORD_0':uv,'TEXCOORD_1':uv,'TEXCOORD_2':uv2,'TEXCOORD_3':uv3};doc=copy.deepcopy(common_doc);out=common_blob;attributes={}
        for key,array in data.items():attributes[key],out=helper['append'](doc,out,array,{2:'VEC2',3:'VEC3',4:'VEC4'}[array.shape[1]])
        index,out=helper['append'](doc,out,np.arange(len(position),dtype='<u4'),'SCALAR','<u4',34963);doc['meshes']=[{'name':case,'primitives':[{'attributes':attributes,'indices':index,'material':0}]}];doc['nodes'][0]['name']=case;path=target/(case+'.glb')
        with path.open('xb') as f:f.write(encode(doc,out))
        samples.append({'case':case,'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':len(position)//3,'grid_vertices':int(positions.shape[0]*positions.shape[1])})
    report={'samples':samples,'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'control_geometry':control_receipt,'candidate_grain_recipe':grain_receipt,'finish':finish,'shared_original_texture_payloads':texture_provenance,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'fields':str(target/'fields142.npz'),'fields_sha256':sha(target/'fields142.npz'),'grain_records':str(target/'grain-records142.json'),'grain_records_sha256':sha(target/'grain-records142.json'),'normal':str(target/'normal-whole142.png'),'normal_sha256':sha(target/'normal-whole142.png'),'fine_height':str(target/'fine-height142.npy'),'fine_height_sha256':sha(target/'fine-height142.npy'),'no_internal_support_mask':True,'unit_dimensions_artistic':[c['tile_bounds'][1]-c['tile_bounds'][0],c['tile_bounds'][3]-c['tile_bounds'][2]],'whole_unit_open_surface_not_wall_solid':True,'control_is_not_old140_render_pixel_equivalent':True,'canonical_changed':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('WHOLE142_BUILT',json.dumps(report),flush=True)


if __name__=='__main__':main()
