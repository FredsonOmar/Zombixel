"""Local authored bounded colour coverage79 over existing78 atlas.
Image-space guides are manual observations, not reference pixels or physical relief.
Only aged atlas image changes; preserved buffers are relocated, never regenerated.
"""
from pathlib import Path
import copy,hashlib,io,json,os,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/roof-patina79'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_glb(path):
    data=Path(path).read_bytes()
    assert struct.unpack_from('<III',data)==(0x46546c67,2,len(data))
    length,kind=struct.unpack_from('<II',data,12)
    assert kind==0x4e4f534a
    tail=data[20+length:];size,kind=struct.unpack_from('<II',tail)
    assert kind==0x004e4942 and size+8==len(tail)
    return json.loads(data[20:20+length]),tail[8:]


def image_slot(doc):
    materials=[m for m in doc['materials'] if m['name']=='primary_canopy_top_finish75']
    assert len(materials)==1
    tex=materials[0]['pbrMetallicRoughness']['baseColorTexture']
    assert tex['texCoord']==1
    return doc['textures'][tex['index']]['source']


def view_bytes(doc,blob,index):
    view=doc['bufferViews'][index];assert view['buffer']==0
    return blob[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]


def artwork(before,guide):
    assert before.mode=='RGB' and before.size==(1024,512)
    width,height=before.size
    mask=Image.new('L',before.size,0);draw=ImageDraw.Draw(mask)
    for polygon in guide['world_xz_polygons']:
        draw.polygon([((x-5.30)/4.40*width-.5,(z-4.05)/2.01*height-.5) for x,z in polygon],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(12))
    yy,xx=np.mgrid[0:height,0:width]
    x=5.30+(xx+.5)/width*4.40;z=4.05+(yy+.5)/height*2.01
    x0,x1,z0,z1=guide['allowed_world_xz'];allowed=(x>x0)&(x<x1)&(z>z0)&(z<z1)
    rng=np.random.default_rng(79031)
    field=np.zeros((height,width),float)
    for nx,ny,weight in ((97,49,.25),(293,157,.45),(1024,512,.30)):
        noise=rng.integers(0,256,(ny,nx),dtype=np.uint8)
        layer=np.asarray(Image.fromarray(noise).resize((width,height),Image.Resampling.BILINEAR),float)/255
        field+=weight*layer
    broken=np.clip((field-.36)*3.6,0,1)
    alpha=np.asarray(mask,dtype=float)/255*broken*.37*allowed
    base=np.asarray(before,dtype=float)
    target=np.minimum(base,np.array((46,61,20)))
    result=np.rint(base*(1-alpha[:,:,None])+target*alpha[:,:,None]).astype(np.uint8)
    return Image.fromarray(result,'RGB')


def replace_image(doc,blob,index,png):
    result=copy.deepcopy(doc)
    slot=doc['images'][index]['bufferView'];view=doc['bufferViews'][slot]
    assert not any(i!=index and image.get('bufferView')==slot for i,image in enumerate(doc['images']))
    assert not any(accessor.get('bufferView')==slot for accessor in doc['accessors'])
    start=view.get('byteOffset',0);old_length=view['byteLength']
    old_end=start+old_length;end=(old_end+3)//4*4
    assert blob[old_end:end]==b'\0'*(end-old_end)
    replacement=png+b'\0'*(-len(png)%4)
    content=blob[:start]+replacement+blob[end:]
    delta=len(replacement)-(end-start)
    for i,current in enumerate(result['bufferViews']):
        offset=current.get('byteOffset',0)
        if i==slot:current['byteLength']=len(png)
        elif offset>=end:current['byteOffset']=offset+delta
        else:assert offset+current['byteLength']<=start
    result['buffers'][0]['byteLength']=doc['buffers'][0]['byteLength']+delta
    text=json.dumps(result,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(content))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(content),0x004e4942)+content


def main():
    target=Path(os.environ.get('PATINA79_OUT',str(OUT/'candidate-soft'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned79 target required')
    claim=json.loads((OUT/'claim.json').read_text())
    if claim['owner']!='soviet-housing-conversation-video-exterior':raise RuntimeError('Owner79 mismatch')
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    assert sha(OUT/'guide79.json')==claim['guide_sha256']
    guide=json.loads((OUT/'guide79.json').read_text());payloads=[]
    for row in claim['before78_models']:
        assert sha(row['path'])==row['sha256']
        path=Path(row['path']);data=path.read_bytes()
        if path.stem.endswith('_envelhecido'):
            doc,blob=read_glb(path);index=image_slot(doc)
            with Image.open(io.BytesIO(view_bytes(doc,blob,doc['images'][index]['bufferView']))) as im:
                im.load();image=artwork(im,guide)
            memory=io.BytesIO();image.save(memory,format='PNG')
            data=replace_image(doc,blob,index,memory.getvalue())
        payloads.append((path.name,data))
    target.mkdir()
    for name,data in payloads:
        path=target/name
        with path.open('xb') as handle:handle.write(data)
        print('PATINA79_MODEL',str(path),sha(path),flush=True)
    for row in claim['before78_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
