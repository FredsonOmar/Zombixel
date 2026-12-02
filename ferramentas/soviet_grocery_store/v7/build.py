"""Entrance-only metal finish; exact original mesh data and approved sign stay."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import io
import json
import os
import struct
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
CONTRACT=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
BASE=ROOT/'output/soviet-grocery-store/v7-door-metal'
SOURCE=ROOT/CONTRACT['baseline']
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
spec=importlib.util.spec_from_file_location('grocery_container',ROOT/'ferramentas/soviet_grocery_store/v5/build.py')
container=importlib.util.module_from_spec(spec);spec.loader.exec_module(container)


def noise(rng,h,w,rows,cols):
    return np.asarray(Image.fromarray(rng.random((rows,cols),dtype=np.float32)).resize((w,h),Image.Resampling.BICUBIC),dtype=np.float32)


def png(a):
    b=io.BytesIO();Image.fromarray(np.uint8(np.clip(a,0,255))).save(b,format='PNG');return b.getvalue()


def author_maps():
    h,w=1024,768;rng=np.random.default_rng(71421)
    u=np.linspace(0,1,w,dtype=np.float32)[None,:];height=np.linspace(3.61,.67,h,dtype=np.float32)[:,None]
    cloud=noise(rng,h,w,18,16)-.5
    grain=noise(rng,h,w,250,170)-.5
    grit=rng.random((h,w),dtype=np.float32)-.5
    # Neutral cool-grey mineral paint, not new coloured decoration.
    lower=(height<1.72).astype(np.float32)
    base=np.array((115,120,116))[None,None,:]+lower[:,:,None]*np.array((15,15,15))[None,None,:]
    value=cloud*11+grain*8+grit*4
    rgb=base+value[:,:,None]
    bottom=np.exp(-np.maximum(height-.72,0)*7)*(noise(rng,h,w,4,36)*.6+.4)
    edges=np.zeros((h,w),dtype=np.float32)
    # Existing side/central profile locations in the model's entrance envelope.
    for x in (-3.85,-3.42,-1.98,-1.60):
        at=(x+3.9)/2.35
        edges+=np.exp(-((u-at)/.012)**2)
    for z in (.72,1.70,3.13,3.58):edges+=np.exp(-((height-z)/.018)**2)
    breakup=noise(rng,h,w,200,140)
    tiny_wear=np.clip((breakup-.63)*8,0,1)*np.clip(edges,0,1)
    oxide=bottom*.7+tiny_wear*.5
    rgb-=bottom[:,:,None]*23
    rgb=rgb*(1-oxide[:,:,None]*.32)+np.array((104,85,65))[None,None,:]*(oxide[:,:,None]*.32)
    # Sparse irregular fine scratches, not dense procedural stripes.
    scratch=Image.new('L',(w,h));d=ImageDraw.Draw(scratch)
    for _ in range(70):
        x=int(rng.integers(0,w));y=int(rng.integers(int(h*.40),h))
        d.line([(x,y),(x+int(rng.integers(-5,6)),y+int(rng.integers(2,18)))],fill=int(rng.integers(18,60)),width=1)
    sc=np.asarray(scratch,dtype=np.float32)/255
    rgb+=sc[:,:,None]*28
    rough=np.clip(.84+cloud*.10+bottom*.06+tiny_wear*.03,0,1)
    orm=np.zeros((h,w,3),dtype=np.uint8);orm[:,:,1]=np.uint8(rough*255);orm[:,:,2]=255
    return {'entrance-paint-base.png':png(rgb),'entrance-paint-roughness.png':png(orm)}


def build(out):
    out=Path(out).resolve();out.relative_to(BASE.resolve())
    if out.exists():raise FileExistsError('Fresh candidate required')
    raw=SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CONTRACT['baseline_sha256']:raise RuntimeError('Approved source drift')
    approved=json.loads((ROOT/'output/soviet-grocery-store/v6-reference-sign/sign-visual-acceptance.json').read_text(encoding='utf-8'))
    if approved['model_sha256']!=CONTRACT['baseline_sha256'] or approved['sign_visual_acceptance']!='approved':raise RuntimeError('Sign acceptance drift')
    a=Audit(SOURCE);report=a.run()
    if report['errors']:raise RuntimeError(report['errors'])
    doc,original=container.unpack(raw)
    if any(any(k in n for k in ('matrix','translation','rotation','scale','children')) for n in doc['nodes']):raise ValueError('Selection expects baked identity nodes')
    result=copy.deepcopy(doc)
    # Keep complete old BIN chunk byte-prefix and existing resource definitions.
    packed=bytearray(original)
    def view(payload,extras=None):
        while len(packed)%4:packed.append(0)
        index=len(result['bufferViews']);v={'buffer':0,'byteOffset':len(packed),'byteLength':len(payload)}
        if extras:v.update(extras)
        result['bufferViews'].append(v);packed.extend(payload);return index
    def accessor(payload,component,kind,count,target):
        idx=len(result['accessors']);vi=view(payload,{'target':target})
        result['accessors'].append({'bufferView':vi,'componentType':component,'count':count,'type':kind});return idx
    generated=author_maps()
    result.setdefault('samplers',[]).append({'wrapS':33071,'wrapT':33071,'magFilter':9729,'minFilter':9987})
    sampler=len(result['samplers'])-1
    new_textures={}
    for name,payload in generated.items():
        vi=view(payload);image=len(result['images']);result['images'].append({'bufferView':vi,'mimeType':'image/png','name':name[:-4]})
        index=len(result['textures']);result['textures'].append({'source':image,'sampler':sampler});new_textures[name]=index
    selections=[]
    for mi,mesh in enumerate(doc['meshes']):
        for pi,p in enumerate(mesh['primitives']):
            role=doc['materials'][p['material']]['name']
            for label,s in CONTRACT['selection_Zup'].items():
                if role!=s['original_material']:continue
                xyz=np.asarray(a.accessor(p['attributes']['POSITION'])[1],dtype=np.float32)
                zup=xyz[:,[0,2,1]]*np.array([1,-1,1],dtype=np.float32)
                ids=np.asarray(a.accessor(p['indices'])[1],dtype=np.uint32).reshape(-1,3)
                lo=np.array([s[k][0] for k in 'xyz']);hi=np.array([s[k][1] for k in 'xyz'])
                choose=((zup>=lo)&(zup<=hi)).all(axis=1)[ids].all(axis=1)
                if not choose.any():raise RuntimeError('No selected '+label)
                if choose.all():raise RuntimeError('Unexpected whole shared material selection')
                newmat=copy.deepcopy(doc['materials'][p['material']]);newmat['name']='Entrance worn paint - '+label
                pbr=newmat['pbrMetallicRoughness'];pbr['baseColorFactor']=[1,1,1,1]
                pbr['baseColorTexture']={'index':new_textures['entrance-paint-base.png'],'texCoord':1}
                pbr['roughnessFactor']=1
                pbr['metallicRoughnessTexture']={'index':new_textures['entrance-paint-roughness.png'],'texCoord':1}
                mat=len(result['materials']);result['materials'].append(newmat)
                uv=np.c_[(zup[:,0]+3.9)/2.35,1-(zup[:,2]-.67)/2.94].astype('<f4')
                uv_index=accessor(uv.tobytes(),5126,'VEC2',len(xyz),34962)
                keep=ids[~choose].astype('<u4').ravel();selected=ids[choose].astype('<u4').ravel()
                old_primitive=result['meshes'][mi]['primitives'][pi]
                old_primitive['indices']=accessor(keep.tobytes(),5125,'SCALAR',len(keep),34963)
                newp=copy.deepcopy(p);newp['indices']=accessor(selected.tobytes(),5125,'SCALAR',len(selected),34963)
                newp['material']=mat;newp['attributes']['TEXCOORD_1']=uv_index
                result['meshes'][mi]['primitives'].append(newp)
                selections.append({'scope':label,'source_material':role,'new_material':newmat['name'],'triangles':int(choose.sum()),'bounds_Zup':[zup[ids[choose]].reshape(-1,3).min(0).tolist(),zup[ids[choose]].reshape(-1,3).max(0).tolist()]})
    if {x['scope']:x['triangles'] for x in selections}!={'door_frame':864,'lower_panels':324}:raise RuntimeError('Selection changed: '+repr(selections))
    result['buffers'][0]['byteLength']=len(packed)
    text=json.dumps(result,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4);packed+=b'\0'*(-len(packed)%4)
    data=struct.pack('<4sII',b'glTF',2,28+len(text)+len(packed))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(packed),b'BIN\0')+packed
    out.mkdir(parents=True);maps=out/'maps';maps.mkdir()
    for name,payload in generated.items():(maps/name).write_bytes(payload)
    model=out/'soviet_grocery_store_v7.glb'
    with model.open('xb') as f:f.write(data)
    audited=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audited,indent=2)+'\n',encoding='utf-8')
    if audited['errors']:raise RuntimeError(audited['errors'])
    meta={'id':'soviet_grocery_store_v7','label':'Mercearia - acabamento metalico da entrada','sha256':hashlib.sha256(data).hexdigest(),**audited['statistics'],'render_mesh_instances':sum(len(result['meshes'][n['mesh']]['primitives']) for n in result['nodes'] if 'mesh' in n),'baseline_sha256':CONTRACT['baseline_sha256'],'scope':CONTRACT['target'],'selections':selections,'human_visual_acceptance':'pending','approved_sign_preserved':True,'engine_gameplay_integration':'not_authorized','method':'Local selected-face material split and original authored albedo/roughness atlas; geometry untouched.'}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (maps/'provenance.json').write_text(json.dumps({'category':'Texturas','method':'Original deterministic NumPy/Pillow raster artwork; no photo projection or downloaded assets','items':[{'path':k,'sha256':hashlib.sha256(v).hexdigest()} for k,v in generated.items()]},indent=2)+'\n',encoding='utf-8')
    print(json.dumps(meta,ensure_ascii=False))

if __name__=='__main__':build(os.environ.get('GROCERY_V7_OUT',str(BASE/'candidate')))
