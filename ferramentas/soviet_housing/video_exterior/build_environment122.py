"""122 green-polarity-only diagnostic candidate; all accepted geometry and previous images kept."""
from pathlib import Path
import copy,hashlib,io,json,os,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment122'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('ENVIRONMENT122_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment122 output required')
    c=json.loads((OUT/'claim-candidate122.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    required={Path(__file__).resolve(),*[Path(__file__).with_name(n).resolve() for n in ('build_bulb81.py','build_inward95.py','polarity_control122.py',)]};deps={Path(p).resolve():v for p,v in c.get('recipe_dependencies',{}).items()};assert required.issubset(deps),'Missing recipe dependencies'
    for p in required:assert sha(p)==deps[p],'Recipe dependency changed: '+str(p)
    for k in ('source_delivery','accepted_sill','reference','accepted_variation','polarity_control'):assert sha(c[k])==c[k+'_sha256']
    for p,v in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==v
    for row in json.loads(Path(c['accepted_sill']).read_text())['models_preserved']:assert sha(row['path'])==row['sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    rd=load('build_bulb81.py')['read'];encode=load('build_inward95.py')['encode'];outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=rd(row['path']);doc=copy.deepcopy(old);assert len(doc['images'])==len(doc['textures'])==48;mat=doc['materials'][74];assert mat['name']=='first_window_environment103_fine_stucco' and mat['normalTexture']=={'index':47,'texCoord':0,'scale':1.65};assert [(i,j,doc['accessors'][p['indices']]['count']//3) for i,m in enumerate(doc['meshes']) for j,p in enumerate(m['primitives']) if p.get('material')==74]==[(1,1,752)];assert doc['textures'][47]['sampler']==8
        image_index=doc['textures'][47]['source'];assert image_index==47;v=doc['bufferViews'][doc['images'][image_index]['bufferView']];image=Image.open(io.BytesIO(original[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]));image.load();assert image.mode=='RGB' and image.size==(2048,2048);a=np.array(image);a[:,:,1]=255-a[:,:,1];encoded=io.BytesIO();Image.fromarray(a).save(encoded,format='PNG');png=encoded.getvalue()
        blob=original+b'\0'*(-len(original)%4);view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(png)});blob+=png+b'\0'*(-len(png)%4);doc['images'].append({'name':'first_window_polarity122_authored_normal','mimeType':'image/png','bufferView':view});doc['textures'].append({'name':'first_window_polarity122_authored_normal','source':48,'sampler':8});mat['normalTexture']['index']=48;doc['nodes'][0]['extras']['environment122']={'scope':c['scope'],'normal_image':48,'normal_texture':48,'material':74,'all_prior_normals_preserved':True,'strength_unchanged116':1.65,'geometry_changed':False,'allcolor_roughness_acceptedwindow_sill115_exact':True,'kind':'Green-onlypolaritycorrectionfromknownpositiveheightcontrol;cosmeticnormalnotgeometry/scan','visual_approval':'pending'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT122_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
