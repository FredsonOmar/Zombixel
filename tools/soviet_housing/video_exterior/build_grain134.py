"""134 local normal finish on132; every geometric attribute and image remains.
Only fine51200triangles use cloned material/new authored normal atlas and UV3.
The original normal remains consumed outside. Not displacement or photo texture.
"""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment134'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('GRAIN134_OUT',str(OUT/'sample'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned134output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for p,v in c['frozen_inputs'].items():assert sha(p)==v,p
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')));val=runpy.run_path(str(Path(__file__).with_name('build_patch127.py')))['values'];encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode'];surface=runpy.run_path(str(Path(__file__).with_name('surface_grain134.py')))
    doc,blob=helper['read'](c['source_model']);doc=copy.deepcopy(doc);old_bin=len(blob);p=doc['meshes'][0]['primitives'][0];assert len(doc['images'])==3 and len(doc['materials'])==1
    normal=doc['images'][doc['textures'][doc['materials'][0]['normalTexture']['index']]['source']];view=doc['bufferViews'][normal['bufferView']];payload=blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
    png,field,records=surface['compose'](payload,c);blob+=b'\0'*(-len(blob)%4);view_index=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(png)});blob+=png+b'\0'*(-len(png)%4)
    image_index=len(doc['images']);doc['images'].append({'name':'local134_composed_polarity122_angular_grain','mimeType':'image/png','bufferView':view_index});sampler_index=len(doc['samplers']);doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071});texture_index=len(doc['textures']);doc['textures'].append({'name':'local134_composed_polarity122_angular_grain','source':image_index,'sampler':sampler_index})
    material=copy.deepcopy(doc['materials'][0]);material['name']='first_window_granules134_plaster';material['normalTexture']={'index':texture_index,'texCoord':3,'scale':1.65};material['extras']={'scope':c['scope'],'kind':'Normal-map shading only, macrogeometry unchanged132; new photographic reference not sampled as texture.','previous_metadata_source_material':0,'visual_approval':'pending'};doc['materials'].append(material)
    pos=val(doc,blob,p['attributes']['POSITION']);x0,x1,y0,y1=c['atlas_bounds'];uv=np.column_stack(((pos[:,0].astype(float)-x0)/(x1-x0),(pos[:,1].astype(float)-y0)/(y1-y0)));uv_index,blob=helper['append'](doc,blob,uv,'VEC2')
    old_indices=doc['accessors'][p['indices']];assert old_indices['count']==368000*3;prefix=c['outside_triangle_count']*3
    coarse=copy.deepcopy(old_indices);coarse['count']=prefix;coarse_index=len(doc['accessors']);doc['accessors'].append(coarse)
    fine=copy.deepcopy(old_indices);fine['count']=old_indices['count']-prefix;fine['byteOffset']=old_indices.get('byteOffset',0)+prefix*4;fine_index=len(doc['accessors']);doc['accessors'].append(fine)
    first=copy.deepcopy(p);first['indices']=coarse_index;second=copy.deepcopy(p);second['indices']=fine_index;second['material']=1;second['attributes']['TEXCOORD_3']=uv_index;doc['meshes'][0]['primitives']=[first,second]
    target.mkdir();path=target/'candidate134.glb'
    with path.open('xb') as f:f.write(encode(doc,blob))
    png_path=target/'normal-grain134.png'
    with png_path.open('xb') as f:f.write(png)
    height_path=target/'height-grain134.npy'
    with height_path.open('xb') as f:np.save(f,field,allow_pickle=False)
    recipe=target/'grain-records134.json'
    with recipe.open('x',encoding='utf-8') as f:json.dump({'records':records,'seed':134031,'photo_pixels_used':False,'normal_only_not_displacement':True},f)
    report={'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size,'triangles':368000,'source_model':c['source_model'],'source_sha256':sha(c['source_model']),'generator_sha256':sha(__file__),'claim_sha256':sha(OUT/'claim.json'),'old_bin_prefix_bytes':old_bin,'normal_png':str(png_path),'normal_png_sha256':sha(png_path),'height_field':str(height_path),'height_field_sha256':sha(height_path),'grain_records':str(recipe),'grain_records_sha256':sha(recipe),'normal_dimensions':[512,512],'atlas_bounds':c['atlas_bounds'],'fine_material_triangles':(old_indices['count']-prefix)//3,'outside_material_triangles':prefix//3,'old_geometric_attributes_and_all_prior_image_payloads_exact':True,'new_UV_channel':3,'old_normal_in_composite':True,'old_normal_remains_outside':True,'normal_strength':1.65,'geometry_changed':False,'new_projection_or_microshadows_claimed':False,'integrated':False}
    with (target/'manifest.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print('GRAIN134_BUILT',path,report['sha256'],flush=True)


if __name__=='__main__':main()
