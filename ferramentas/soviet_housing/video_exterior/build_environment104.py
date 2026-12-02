"""104 local light mineral finish on existing window return triangles only."""
from pathlib import Path
import copy,hashlib,io,json,os,runpy
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/environment104'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def artwork():
    rng=np.random.default_rng(104771);noise=rng.normal(0,1.5,(512,512));a=np.rint(np.clip(np.array((218,213,202))+noise[:,:,None],0,255)).astype(np.uint8);image=Image.fromarray(a);b=io.BytesIO();image.save(b,format='PNG');return image,b.getvalue()


def main():
    target=Path(os.environ.get('ENVIRONMENT104_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned environment104 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    for key in ('source_delivery','accepted_window','reference'):assert sha(c[key])==c[key+'_sha256']
    for p,dig in json.loads(Path(c['source_delivery']).read_text())['sources'].items():assert sha(p)==dig
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    def load(n):return runpy.run_path(str(Path(__file__).with_name(n)))
    h=load('build_bulb81.py');rd=load('build_door86.py')['accessor'];embed=load('build_detail97.py')['embed'];encode=load('build_inward95.py')['encode'];image,png=artwork();outputs=[]
    for row in c['source_models']:
        assert sha(row['path'])==row['sha256'];old,original=h['read'](row['path']);doc=copy.deepcopy(old);blob=original;p=old['meshes'][45]['primitives'][0];mat=old['materials'][p['material']];assert mat['name']=='primary_window_mineral_returns' and mat['pbrMetallicRoughness']['roughnessFactor']==.96
        ix=rd(old,original,p['indices']).reshape(-1,3);ps=rd(old,original,p['attributes']['POSITION']);t=ps[ix];selected=((t[:,:,0]>6.8)&(t[:,:,0]<8.2)&(t[:,:,1]>3)&(t[:,:,1]<6.1)&(t[:,:,2]>4)&(t[:,:,2]<4.6)).all(axis=1);assert np.flatnonzero(selected).tolist()==list(range(42));assert len(ix)==168
        texture,blob=embed(doc,blob,'first_window_returns104_authored_color',image,lambda im:png);sampler=doc['samplers'][doc['textures'][texture]['sampler']];sampler['wrapS']=sampler['wrapT']=10497
        local=copy.deepcopy(mat);local['name']='first_window_returns104_light_mineral';local['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,1];local['pbrMetallicRoughness']['baseColorTexture']={'index':texture,'texCoord':0};source=next(m for m in old['materials'] if m['name']=='first_window_environment103_fine_stucco');local['normalTexture']=copy.deepcopy(source['normalTexture']);local['normalTexture']['scale']=.12;local['extras']={'scope':c['scope'],'kind':'Authorallightmattecolor/finecosmeticgrain, noemissionorhiddenfixings. Existinginvisiblepierextensionssharefinish; noengineeringorphysicalmeasurement.','prior_description_historical':copy.deepcopy(mat.get('extras',{}))};newmat=len(doc['materials']);doc['materials'].append(local)
        keep=copy.deepcopy(p);keep['indices'],blob=h['append'](doc,blob,ix[~selected].ravel(),'SCALAR','<u4',34963);new=copy.deepcopy(p);new['material']=newmat;new['indices'],blob=h['append'](doc,blob,ix[selected].ravel(),'SCALAR','<u4',34963);doc['meshes'][45]['primitives']=[keep,new]
        doc['nodes'][0]['extras']['environment104']={'scope':c['scope'],'finish_reassigned_triangles':42,'geometry_changed':False,'basecolor_image_added':1,'existing103normal_reused_scale':.12,'roughness_unchanged':True,'visual_approval':'pending','remaining':'Outerplasteredge/sill/understain andliteralphotofidelityunresolved.'};outputs.append((row['case'],Path(row['path']).name,encode(doc,blob)))
    target.mkdir()
    for case,name,data in outputs:
        folder=target/case;folder.mkdir();p=folder/name
        with p.open('xb') as f:f.write(data)
        print('ENVIRONMENT104_MODEL',case,p,sha(p),flush=True)
    for row in c['source_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
