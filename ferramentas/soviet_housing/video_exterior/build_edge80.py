"""Scoped existing trim recolour80; retains complete original79 BIN prefix.
Local script-authored colour trial, not measured real material or hidden wear.
"""
from pathlib import Path
import copy,hashlib,json,os,struct
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/edge-tone80'
NAME='primary_canopy_edge_tone80'
SRGB=(120,126,129)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def linear(value):
    value=value/255
    return value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4


def read(path):
    data=Path(path).read_bytes()
    assert struct.unpack_from('<III',data)==(0x46546c67,2,len(data))
    n,k=struct.unpack_from('<II',data,12);assert k==0x4e4f534a
    nbin,k=struct.unpack_from('<II',data,20+n);assert k==0x004e4942 and 28+n+nbin==len(data)
    return json.loads(data[20:20+n]),data[28+n:]


def accessor(doc,blob,index):
    a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
    assert 'byteStride' not in v and 'sparse' not in a
    count={'SCALAR':1,'VEC3':3}[a['type']]
    dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
    return np.frombuffer(blob,dtype=dtype,count=a['count']*count,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],count)


def append_indices(doc,blob,values):
    values=np.asarray(values,dtype='<u4').ravel();assert len(values)>0
    blob+=b'\0'*(-len(blob)%4);start=len(blob);data=values.tobytes()
    view=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':start,'byteLength':len(data),'target':34963})
    slot=len(doc['accessors']);doc['accessors'].append({'bufferView':view,'componentType':5125,'count':len(values),'type':'SCALAR','min':[int(values.min())],'max':[int(values.max())]})
    return slot,blob+data


def transform(old,original):
    doc=copy.deepcopy(old);blob=original
    source=next(i for i,m in enumerate(doc['materials']) if m['name']=='weathered_roof_metal')
    material=copy.deepcopy(doc['materials'][source]);material['name']=NAME
    material['pbrMetallicRoughness']['baseColorFactor']=[linear(v) for v in SRGB]+[1]
    material['extras']={'scope':'80 only112 preexisting primary canopy edge triangles. Other roof metal users unchanged. Colour approximation over all selected piece faces including unobserved backs, not recovered hidden appearance. Roughness/metallic unchanged79.','source_role':'weathered_roof_metal','authoring':'local analytical colour factor; no new geometry/texture'}
    newslot=len(doc['materials']);doc['materials'].append(material);selected_count=0
    for mesh in doc['meshes']:
        rebuilt=[]
        for primitive in mesh['primitives']:
            if primitive['material']!=source:rebuilt.append(primitive);continue
            indices=accessor(old,original,primitive['indices']).reshape(-1,3)
            positions=accessor(old,original,primitive['attributes']['POSITION'])
            triangles=positions[indices]
            selected=((triangles[:,:,0]>5.25)&(triangles[:,:,0]<9.75)&(triangles[:,:,1]>2.95)&(triangles[:,:,1]<3.70)&(triangles[:,:,2]>4)&(triangles[:,:,2]<6.15)).all(axis=1)
            if not selected.any():rebuilt.append(primitive);continue
            selected_count+=int(selected.sum())
            unchanged=copy.deepcopy(primitive);changed=copy.deepcopy(primitive)
            unchanged['indices'],blob=append_indices(doc,blob,indices[~selected])
            changed['indices'],blob=append_indices(doc,blob,indices[selected]);changed['material']=newslot
            rebuilt.extend((unchanged,changed))
        mesh['primitives']=rebuilt
    assert selected_count==112
    doc['buffers'][0]['byteLength']=len(blob)
    text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
    return struct.pack('<III',0x46546c67,2,28+len(text)+len(blob))+struct.pack('<II',len(text),0x4e4f534a)+text+struct.pack('<II',len(blob),0x004e4942)+blob


def main():
    target=Path(os.environ.get('EDGE80_OUT',str(OUT/'candidate-refined'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned80 target required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    outputs=[]
    for row in claim['before79_models']:
        assert sha(row['path'])==row['sha256'];doc,blob=read(row['path'])
        outputs.append((Path(row['path']).name,transform(doc,blob)))
    target.mkdir()
    for name,data in outputs:
        path=target/name
        with path.open('xb') as f:f.write(data)
        print('EDGE80_MODEL',path,sha(path),flush=True)
    for row in claim['before79_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
