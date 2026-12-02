"""Surface-only revision. Preserve every original mesh and attribute byte."""
from pathlib import Path
import copy
import hashlib
import io
import json
import os
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CONTRACT=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
SOURCE=ROOT/CONTRACT['baseline']
BASE=(ROOT/CONTRACT['output_root']).resolve()
W,H=3072,1536


def sha(data):return hashlib.sha256(data).hexdigest()


def unpack(raw):
    if struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('GLB header')
    length,kind=struct.unpack_from('<I4s',raw,12)
    if kind!=b'JSON':raise ValueError('JSON chunk')
    doc=json.loads(raw[20:20+length]);pos=20+length
    size,kind=struct.unpack_from('<I4s',raw,pos)
    if kind!=b'BIN\x00':raise ValueError('BIN chunk')
    binary=raw[pos+8:pos+8+size]
    return doc,binary


def field(rng,rows,cols):
    a=rng.random((rows,cols),dtype=np.float32)
    return np.asarray(Image.fromarray(a).resize((W,H),Image.Resampling.BICUBIC),dtype=np.float32)


def encoded(array):
    b=io.BytesIO();Image.fromarray(np.uint8(np.clip(array,0,255))).save(b,format='PNG',compress_level=6)
    return b.getvalue()


def maps(role,seed):
    rng=np.random.default_rng(seed)
    # Texture rows are top->bottom; original UV is world-height/6 then glTF flips V.
    x=np.linspace(-6.5,6.5,W,dtype=np.float32)[None,:]
    z=np.linspace(6,0,H,dtype=np.float32)[:,None]
    macro=field(rng,12,25)
    mid=field(rng,170,330)
    fine=field(rng,640,1280)
    grit=rng.random((H,W),dtype=np.float32)-.5
    low=np.exp(-((z-.75)/.85)**2)
    # Broad islands/clear intact zones: avoid a constant global percentile threshold.
    if role=='red':
        threshold=.655-.025*low+.055*np.exp(-((z-3.98)/.40)**2)
        focus=.075*np.exp(-((x+4.15)/.45)**2)*np.exp(-((z-2)/1.8)**2)
        focus+=.055*np.exp(-((x-.10)/.38)**2)*np.exp(-((z-1.05)/.55)**2)
        focus+=.070*np.exp(-((x+5.7)/.5)**2)*np.exp(-((z-.85)/.6)**2)
        base=np.array((153,81,63),dtype=np.float32)
        substrate=np.array((184,177,159),dtype=np.float32)
    elif role=='cream':
        threshold=.70-.075*low
        focus=.14*np.exp(-((x+4.65)/.65)**2)*np.exp(-((z-1.8)/.8)**2)
        focus+=.10*np.exp(-((x-3.6)/.45)**2)*np.exp(-((z-.5)/.8)**2)
        base=np.array((187,180,164),dtype=np.float32)
        substrate=np.array((162,158,146),dtype=np.float32)
    else:
        threshold=.77-.04*low
        focus=np.zeros((H,W),dtype=np.float32)
        base=np.array((136,135,124),dtype=np.float32)
        substrate=np.array((116,115,106),dtype=np.float32)
    score=macro*.30+mid*.43+fine*.27+focus
    exposed=np.clip((score-threshold)*42,0,1)
    # Normalized image-space stochastic grain, colour and actual normal-map relief.
    mineral=(mid-.5)*8+(fine-.5)*9+grit*7
    plaster_tone=(field(rng,28,50)-.5)*15+mineral
    rgb=base[None,None,:]+plaster_tone[:,:,None]
    substrate_tone=mineral*1.25+(macro-.5)*22
    rgb=rgb*(1-exposed[:,:,None])+((substrate[None,None,:]+substrate_tone[:,:,None])*exposed[:,:,None])
    # Leaks descending from the roof/window ledges; not a full cloudy colour layer.
    drip_profile=field(rng,2,185)
    roof_drips=np.clip(drip_profile-.54,0,.42)*np.exp(-np.maximum(4.4-z,0)*1.25)
    frame_positions=sum(np.exp(-((x-c)/.12)**2) for c in (-.65,1.63,3.87,6.1))
    sill_drips=np.clip(field(rng,3,145)-.58,0,.42)*np.exp(-np.maximum(1.30-z,0)*3.2)*(z<1.32)*frame_positions
    damp=np.exp(-np.maximum(z-.12,0)*3.8)*(0.25+macro*.75)
    grime=roof_drips*31+sill_drips*45+damp*36
    if role=='concrete':
        # Roof, canopy and steps share this material: directional wall leaks
        # would become long fake stripes on horizontal concrete. Use isotropic
        # mineral staining here, keeping UVs and every material binding intact.
        grime=np.clip(field(rng,18,35)-.42,0,.5)*18+damp*9
    rgb-=grime[:,:,None]*np.array((1,.98,.84))[None,None,:]
    # Sparse branching hairline cracks, clusters with long intact intervals.
    crack=Image.new('L',(W,H));draw=ImageDraw.Draw(crack)
    for _ in range(18 if role=='cream' else 11):
        px=float(rng.uniform(0,W));py=float(rng.uniform(H*.18,H*.95));path=[(px,py)]
        length=int(rng.integers(8,24))
        for i in range(length):
            px+=float(rng.uniform(-9,9));py+=float(rng.uniform(3,11));path.append((px,py))
            if i==length//2:
                draw.line([(px,py),(px+14,py+18),(px+25,py+32)],fill=80,width=1)
        draw.line(path,fill=int(rng.integers(70,120)),width=1)
    cracks=np.asarray(crack,dtype=np.float32)/255
    rgb-=cracks[:,:,None]*42
    # Edge lift and powdered plaster: support colour loss with subdued microrelief.
    relief=(fine-.5)*.13+grit*.045+(mid-.5)*.17-exposed*.22-cracks*.13
    gy,gx=np.gradient(relief)
    n=np.dstack((-gx*3.8,gy*3.8,np.ones((H,W),dtype=np.float32)))
    n/=np.linalg.norm(n,axis=2)[:,:,None]
    rough=np.clip(.87+(mid-.5)*.10+exposed*.055+grime*.001,0,1)
    # Existing glTF image is already packed: G=roughness B=metal(0), R=0.
    orm=np.zeros((H,W,3),dtype=np.uint8);orm[:,:,1]=np.uint8(rough*255)
    result={role+'-base':encoded(rgb),role+'-normal':encoded((n*.5+.5)*255),role+'-roughness':encoded(orm)}
    return result,exposed


def build(dest):
    dest=Path(dest).resolve();dest.relative_to(BASE)
    if dest.exists():raise FileExistsError('Fresh candidate required: '+str(dest))
    raw=SOURCE.read_bytes()
    if sha(raw)!=CONTRACT['baseline_sha256']:raise RuntimeError('V3 baseline drift')
    if sha((ROOT/CONTRACT['reference']).read_bytes())!=CONTRACT['reference_sha256']:raise RuntimeError('Reference drift')
    claim=json.loads((HERE.parent/'ownership.json').read_text(encoding='utf-8'))
    if claim.get('asset_id')!='soviet_grocery_store' or claim.get('status')!='staged_for_review':raise RuntimeError('Claim drift')
    if claim.get('candidate_sha256')!=CONTRACT['baseline_sha256']:raise RuntimeError('Another candidate owns the active sequence')
    doc,binary=unpack(raw)
    dest.mkdir(parents=True)
    texture_dir=dest/'maps';texture_dir.mkdir()
    generated={};metrics={}
    for role,seed in [('cream',68081),('red',68082),('concrete',68083)]:
        images,mask=maps(role,seed);generated.update(images)
        metrics[role]={'coverage':float(np.mean(mask>.5)),'upper_fascia_coverage':float(np.mean(mask[int(H*(1-4.35/6)):int(H*(1-3.58/6))]>.5)),'lower_band_coverage':float(np.mean(mask[int(H*(1-1.27/6)):int(H*(1-.34/6))]>.5))}
        Image.fromarray(np.uint8(mask*255)).save(texture_dir/(role+'-coverage-mask.png'))
    images_by_view={image['bufferView']:image for image in doc['images']}
    packed=bytearray();views=copy.deepcopy(doc['bufferViews']);replaced=[]
    for i,view in enumerate(views):
        payload=binary[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
        image=images_by_view.get(i)
        if image and image['name'] in generated:
            payload=generated[image['name']];replaced.append(image['name'])
            (texture_dir/(image['name']+'.png')).write_bytes(payload)
        while len(packed)%4:packed.append(0)
        view['byteOffset']=len(packed);view['byteLength']=len(payload);packed.extend(payload)
    if len(replaced)!=9:raise ValueError('Expected exactly nine surface image replacements')
    doc['bufferViews']=views;doc['buffers'][0]['byteLength']=len(packed)
    j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');j+=b' '*((-len(j))%4)
    packed+=b'\x00'*((-len(packed))%4)
    output=struct.pack('<4sII',b'glTF',2,28+len(j)+len(packed))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(packed),b'BIN\x00')+packed
    model=dest/'soviet_grocery_store_v4.glb'
    with model.open('xb') as f:f.write(output)
    sys_path=str(ROOT/'ferramentas/soviet_housing')
    import sys
    sys.path.insert(0,sys_path)
    from validate import Audit
    audit=Audit(model).run()
    (dest/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    if audit['errors']:raise RuntimeError(audit['errors'])
    meta={'id':'soviet_grocery_store_v4','label':'Mercearia — acabamento localizado v4','sha256':sha(output),**audit['statistics'],'baseline_sha256':sha(raw),'method':CONTRACT['method'],'scope':CONTRACT['authorized_scope'],'shared_scope':CONTRACT['shared_scope'],'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','replaced_image_payloads':replaced,'recipe_sha256':sha(Path(__file__).read_bytes()),'contract_sha256':sha((HERE/'revision.json').read_bytes())}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (dest/'surface-metrics.json').write_text(json.dumps(metrics,indent=2)+'\n',encoding='utf-8')
    (texture_dir/'provenance.json').write_text(json.dumps({'category':'Texturas','method':CONTRACT['method'],'images':[{'name':name,'sha256':sha(payload),'size':[W,H]} for name,payload in sorted(generated.items())],'masks':'Authoring diagnostics; not runtime image resources.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'model':str(model),'sha256':sha(output),'bytes':len(output),'changed_images':replaced,'statistics':audit['statistics'],'coverage':metrics}))

if __name__=='__main__':build(os.environ.get('GROCERY_V4_OUT',str(BASE/'candidate-d')))
