"""Bounded colour-only contact wear on the existing two floor-trim atlases.
No new joints, geometry, roughness, normal, glass or illumination changes.
"""
from pathlib import Path
import argparse,copy,hashlib,io,json,struct
import numpy as np
from PIL import Image,ImageFilter
ROOT=Path(__file__).resolve().parents[2]
OUTROOT=ROOT/'output/commercial-office-tower/revision-05'
SOURCE=ROOT/'assets/environment_3d/commercial_office_tower/edificio_comercial_10_acabamento04.glb'
SOURCE_SHA='9bedbb5efc380fb67a1aa74ae611f4b4dc693136cdea5ee629e4e06e4b5cd2fa'
TARGETS={'Floor_00_FacadeTrim':(5.715000152587891,5.965000152587891,[(5.715000152587891,5.965000152587891)]),'Floor_01_FacadeTrim':(.05999999865889549,3.565000057220459,[(.05999999865889549,.4399999976158142),(3.315000057220459,3.565000057220459)])}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(raw):
    magic,version,size=struct.unpack_from('<4sII',raw);assert (magic,version,size)==(b'glTF',2,len(raw))
    n,k=struct.unpack_from('<I4s',raw,12);assert k==b'JSON'
    doc=json.loads(raw[20:20+n]);length,k=struct.unpack_from('<I4s',raw,20+n);assert k==b'BIN\0'
    return doc,raw[28+n:28+n+length]
def pack(doc,data):
    doc['buffers'][0]['byteLength']=len(data)
    j=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
    b=bytes(data)+b'\0'*((-len(data))%4)
    return struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b
def srgb_to_linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def linear_to_srgb(x):return np.where(x<=.0031308,x*12.92,1.055*x**(1/2.4)-.055)
def wear(rgb,lo,hi,bands,seed):
    ref=ROOT/'references/commercial_office_tower/finish-detail/193673a5_image.png'
    assert sha(ref)=='0c241652377ac50e99cf7c7202da7b6ff81eba26da1b553e71bf51be1e91cb5d'
    source=Image.open(ref).convert('RGB')
    # Reviewed face inside the thin fascia, excluding glazing, joint at right and underside shadow.
    strip=source.transform((320,48),Image.Transform.QUAD,(10,281,10,307,285,370,285,345),Image.Resampling.BICUBIC)
    gray=np.asarray(strip.convert('L'),dtype=float)/255
    broad=np.asarray(strip.convert('L').filter(ImageFilter.GaussianBlur(9)),dtype=float)/255
    # Scalar fine wear guide only. Broad lighting removed approximately, not calibrated albedo.
    guide=np.clip((broad-gray)*4.0,0,.30)
    h,w=rgb.shape[:2];y=np.linspace(hi,lo,h)[:,None];x=np.linspace(-14,14,w)[None,:]
    gx=np.minimum(319,np.floor(np.mod((x+2.6)/5.2,1)*320).astype(int))
    field=np.zeros((h,w),float)
    for bottom,top in bands:
        distance=top-y;inside=(y>=bottom)&(y<=top)
        gy=np.minimum(47,np.maximum(0,np.floor(distance/.115*48))).astype(int)
        upper=guide[gy,gx]*inside*(distance>=0)*(distance<=.115)
        # Keep source-guide features near upper contact; do not invent geometric joints.
        field=np.maximum(field,upper)
    output=np.uint8(np.rint(linear_to_srgb(np.clip(srgb_to_linear(rgb/255)*(1-field[...,None]),0,1))*255))
    return output,field

def build(out):
    out=out.resolve();out.relative_to(OUTROOT)
    if out==OUTROOT or out.exists():raise FileExistsError('Fresh candidate child required')
    claim=json.loads((ROOT/'ferramentas/commercial_office_tower/ownership.json').read_text())
    if claim['asset_id']!='commercial_office_tower' or claim['owner']!='commercial-tower-20261117-current' or claim['state']!='delivered':raise RuntimeError('Ownership mismatch')
    assert sha(SOURCE)==SOURCE_SHA
    doc,oldbin=parse(SOURCE.read_bytes());data=bytearray(oldbin);selected={}
    for mesh in doc['meshes']:
        if mesh['name'] not in TARGETS:continue
        assert len(mesh['primitives'])==1
        material=doc['materials'][mesh['primitives'][0]['material']]
        assert material['extras']['origin_material']=='FacadeTrim'
        tid=material['pbrMetallicRoughness']['baseColorTexture']['index'];selected[mesh['name']]=doc['textures'][tid]['source']
    assert set(selected)==set(TARGETS) and len(set(selected.values()))==2
    out.mkdir(parents=True);(out/'textures').mkdir();records=[]
    for name,index in selected.items():
        oldview=doc['bufferViews'][doc['images'][index]['bufferView']];off=oldview.get('byteOffset',0)
        image=Image.open(io.BytesIO(oldbin[off:off+oldview['byteLength']]));image.load();assert image.mode=='RGB' and image.size==(2048,1024)
        rgb=np.array(image);lo,hi,bands=TARGETS[name];result,mask=wear(rgb,lo,hi,bands,50500+index)
        stream=io.BytesIO();Image.fromarray(result).save(stream,format='PNG',compress_level=6);payload=stream.getvalue()
        path=out/'textures'/(name+'_contact_wear.png');path.write_bytes(payload)
        while len(data)%4:data.append(0)
        view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':len(payload)});data.extend(payload)
        doc['images'][index]['bufferView']=view
        records.append({'mesh':name,'image':index,'old_view':oldview,'new_view':view,'path':str(path),'sha256':sha(path),'changed_pixels':int(np.count_nonzero(np.any(result!=rgb,axis=2))),'maximum_linear_darken':float(mask.max()),'bands':bands})
    model=out/'edificio_comercial_contatos05.glb';model.write_bytes(pack(doc,data))
    meta=json.loads(SOURCE.with_suffix('.asset.json').read_text(encoding='utf8'))
    meta.update({'revision_id':'05','label':'Edifício comercial — desgaste localizado dos frisos','sha256':sha(model),'model_path':str(model),'source_builder':'ferramentas/commercial_office_tower/build_v5_ref.py','base_model_sha256':SOURCE_SHA,'method':'colour-only derivative of retained04; two existing trim albedos changed, all other resources exact','contact_wear':records,'human_appearance_approved':False,'full_photorealism_achieved':False,'limitations':['Scalar photographic wear guide from reviewed fascia quad, broad light approximately removed; no RGB projection or physical calibration.','Two shared facade-trim atlases cover ground and repeated upper floors, including their existing returns/caps; roof/pier/glass/interior unchanged.','Upper-floor pattern repeats with existing instanced floor mesh.','No physical chips, new joints, changed shading frames, optical improvement, engine integration or gameplay.'],'recipe_dependencies':{str(Path(__file__)):sha(Path(__file__))},'reference_guide':{'source':'references/commercial_office_tower/finish-detail/193673a5_image.png','sha256':'0c241652377ac50e99cf7c7202da7b6ff81eba26da1b553e71bf51be1e91cb5d','source_quad':[10,281,10,307,285,370,285,345],'strip_resolution':[320,48],'approximate_photographic_light_removal':True,'RGB_projected':False}})
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'model':str(model),'sha256':sha(model),'contact_wear':records},ensure_ascii=False));return model
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);build(p.parse_args().out)
