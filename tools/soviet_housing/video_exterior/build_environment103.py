"""103 local facade color+fine normal, accepted102 geometry exact."""
from pathlib import Path
import copy,hashlib,io,json,os,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment103'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT103_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment103 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('source_delivery','accepted_window','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');rd=load('build_door86.py')['accessor'];embed=load('build_detail97.py')['embed'];surface=load('surface_environment103.py');encode=load('build_inward95.py')['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;p=old['meshes'][1]['primitives'][0];mat=old['materials'][p['material']];assert mat['name']=='exposed_aggregate_facade' and mat['pbrMetallicRoughness']['baseColorTexture']['texCoord']==1
        imindex=old['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source'];image=old['images'][imindex];view=old['bufferViews'][image['bufferView']];before=Image.open(io.BytesIO(original[view['byteOffset']:view['byteOffset']+view['byteLength']]));before.load();art,_,_=surface['layers'](before)
        texture,blob=embed(doc,blob,'first_window_environment103_authored_albedo',art,surface['png']);normal,blob=embed(doc,blob,'first_window_environment103_authored_normal',surface['normal_grain'](),surface['png']);sampler=doc['samplers'][doc['textures'][normal]['sampler']];sampler['wrapS']=sampler['wrapT']=10497
        newmat=copy.deepcopy(mat);newmat['name']='first_window_environment103_fine_stucco';newmat['pbrMetallicRoughness']['baseColorTexture']={'index':texture,'texCoord':2};newmat['normalTexture']={'index':normal,'texCoord':0,'scale':1.0};newmat['extras']={'scope':c['scope'],'old_finish_description_historical':copy.deepcopy(mat.get('extras',{})),'kind':'Localauthoredcolorandcosmeticfine-normalgrain. OriginalUV0/tangents/roughnessretained. Not scan/referencepixels/meshdisplacement.'};newmi=len(doc['materials']);doc['materials'].append(newmat)
        ix=rd(old,original,p['indices']).reshape(-1,3);ps=rd(old,original,p['attributes']['POSITION']);t=ps[ix];keep=((t[:,:,0]>5.99)&(t[:,:,0]<9.01)&(t[:,:,1]>3.24)&(t[:,:,1]<5.96)&(t[:,:,2]>4.49)).all(axis=1);assert int(keep.sum())==38
        q=copy.deepcopy(p);q['material']=newmi;q['indices'],blob=h['append'](doc,blob,ix[keep].ravel(),'SCALAR','<u4',34963);uv=np.column_stack(((ps[:,0].astype(float)-6)/3,(5.95-ps[:,1].astype(float))/2.7));q['attributes']['TEXCOORD_2'],blob=h['append'](doc,blob,uv,'VEC2');retained=copy.deepcopy(p);retained['indices'],blob=h['append'](doc,blob,ix[~keep].ravel(),'SCALAR','<u4',34963);doc['meshes'][1]['primitives']=[retained,q]
        doc['nodes'][0]['extras']['environment103']={'scope':c['scope'],'front_triangles':38,'geometry_changed':False,'color_atlas_added':1,'normal_map_added':1,'roughness_preserved':True,'accepted_window_sha256':c['accepted_window_sha256'],'visual_approval':'pending','edge_geometry_and_sill_corrections':'notdonebythismaterialpass'}
        outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT103_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
