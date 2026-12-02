"""Aged-only authored paint colour85; existing84 geometry/old buffers retained."""
from pathlib import Path
import copy,hashlib,io,json,os,runpy,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/entry-wear85'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def linear(v):
    v=v/255
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4


def transform(before,original):
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='wear85_buffer_helpers')
    source=runpy.run_path(str(Path(__file__).with_name('paint_loss85.py')),run_name='wear85_local_art')
    doc=copy.deepcopy(before);blob=original
    slot=next(i for i,m in enumerate(doc['materials']) if m['name']=='primary_headwall_bluegreen61')
    pbr=doc['materials'][slot]['pbrMetallicRoughness'];assert pbr['baseColorFactor']==[linear(v) for v in (59,103,103)]+[1]
    assert 'baseColorTexture' not in pbr
    im=source['artwork']();memory=io.BytesIO();im.save(memory,format='PNG');png=memory.getvalue()
    blob+=b'\0'*(-len(blob)%4);imageview=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(png)});blob+=png
    image=len(doc['images']);doc['images'].append({'name':'authored_visible_wall_paintloss85','mimeType':'image/png','bufferView':imageview})
    sampler=len(doc['samplers']);doc['samplers'].append({'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071})
    texture=len(doc['textures']);doc['textures'].append({'sampler':sampler,'source':image})
    pbr['baseColorFactor']=[1,1,1,1];pbr['baseColorTexture']={'index':texture,'texCoord':1}
    material=doc['materials'][slot];origin=copy.deepcopy(material.get('extras',{}))
    material['extras']={'scope':'85 existing126painttriangles, aged only. New local UV1base-colour atlas with sparse left/right-dominant connected paintloss. UV0 and geometry/normal/roughness exact84. Projection includes some already selected edge/back surfaces; not observed hidden detail or physical fracture.','method':'local original procedural colour artwork; no reference pixels','previous_extras84':origin}
    count=0;primitive_count=0
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            if primitive['material']!=slot:continue
            positions=helper['get'](before,original,primitive['attributes']['POSITION'])
            coords=[source['uv'](p) for p in positions]
            primitive['attributes']['TEXCOORD_1'],blob=helper['append'](doc,blob,coords,'VEC2')
            count+=doc['accessors'][primitive['indices']]['count']//3;primitive_count+=1
    assert count==126 and primitive_count==4
    doc['nodes'][0]['extras']['paint_assignment85']={'supersedes_finish_of':'paint_assignment84; users unchanged','triangles':126,'scope':'Only aged colour atlas and UV1 consumption change; original inactive UV1 replaced on3primitives, added on1. All original buffers retained. No physical paint relief or hidden view inferred.'}
    doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    binary=blob+b'\0'*(-len(blob)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(binary))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(binary),0x004e4942)+binary


def main():
    target=Path(os.environ.get('WEAR85_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned85 target required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256'];assert sha(claim['top_approval'])==claim['top_approval_sha256']
    assert sha(claim['previous_delivery'])==claim['previous_delivery_sha256']
    helper=runpy.run_path(str(Path(__file__).with_name('build_bulb81.py')),run_name='wear85_glb_reader');outputs=[]
    for row in claim['before84_models']:
        assert sha(row['path'])==row['sha256'];p=Path(row['path']);data=p.read_bytes()
        if p.stem.endswith('_envelhecido'):
            doc,blob=helper['read'](p);data=transform(doc,blob)
        outputs.append((p.name,data))
    target.mkdir()
    for name,data in outputs:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('WEAR85_MODEL',p,sha(p),flush=True)
    for row in claim['before84_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
