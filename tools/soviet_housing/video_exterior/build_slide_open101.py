"""Static inspection pose: move existing left sash, retain closed source."""
from pathlib import Path
import copy,hashlib,json,os,runpy
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/sliding-window101/open-inspection'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target=Path(os.environ.get('SLIDE_OPEN101_OUT',str(OUT/'candidate'))).resolve()
    if target.exists() or target==OUT.resolve() or not target.is_relative_to(OUT.resolve()):raise RuntimeError('Fresh owned open101 output required')
    c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
    assert sha(c['source']['path'])==c['source']['sha256']
    assert sha(c['delivery'])==c['delivery_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP')==c['STOP_sha256']
    for p,dig in json.loads(Path(c['delivery']).read_text())['sources'].items():assert sha(p)==dig
    h=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')))
    rd=runpy.run_path(str(Path(__file__).with_name('build_door86.py')))['accessor']
    tx=runpy.run_path(str(Path(__file__).with_name('build_fit91.py')))['transform']
    encode=runpy.run_path(str(Path(__file__).with_name('build_inward95.py')))['encode']
    old,original=h['read'](c['source']['path']);doc=copy.deepcopy(old);blob=original
    moving=[]
    for mi,m in enumerate(old['meshes']):
        for pi,p in enumerate(m['primitives']):
            material=old['materials'][p['material']]['name']
            if m['name'].startswith('first_window101_left_') or material=='first_window98_left_glazing':moving.append((mi,pi))
    assert len(moving)==5
    for mi,pi in moving:
        p=old['meshes'][mi]['primitives'][pi]
        q,blob=tx(doc,blob,old,original,p,rd,h['append'],np.eye(3),np.array((c['displacement_x'],0.,0.)))
        doc['meshes'][mi]['primitives'][pi]=q
    mi=next(i for i,m in enumerate(old['meshes']) if m['name']=='first_window101_visible_seals');p=old['meshes'][mi]['primitives'][0]
    ix=rd(old,original,p['indices']).reshape(-1,3);assert len(ix)==96
    vertices=rd(old,original,p['attributes']['POSITION'])[ix]
    assert (vertices[:48,:,2]<4.17).all() and (vertices[48:,:,2]>4.22).all()
    attrs={}
    for key,a in p['attributes'].items():
        values=rd(old,original,a)[ix.ravel()].copy()
        if key=='POSITION':values[:48*3,0]=(values[:48*3,0].astype(float)+c['displacement_x']).astype(np.float32)
        attrs[key],blob=h['append'](doc,blob,values,old['accessors'][a]['type'])
    indices,blob=h['append'](doc,blob,np.arange(ix.size,dtype='<u4'),'SCALAR','<u4',34963)
    q=copy.deepcopy(p);q['attributes']=attrs;q['indices']=indices;doc['meshes'][mi]['primitives'][0]=q
    doc['nodes'][0]['extras']['sliding_open101_inspection']={'closed_description_is_historical':True,'source_sha256':c['source']['sha256'],'left_leaf_translation_x':c['displacement_x'],'moving_primitive_slots':moving,'moving_seal_triangles':48,'scope':c['pose'],'backing_retained':True,'interior_authored':False}
    data=encode(doc,blob);target.mkdir();p=target/'bloco_baixo_video_envelhecido_janela_aberta.glb'
    with p.open('xb') as f:f.write(data)
    assert sha(c['source']['path'])==c['source']['sha256'];print('SLIDE_OPEN101_MODEL',p,sha(p),flush=True)


if __name__=='__main__':main()
