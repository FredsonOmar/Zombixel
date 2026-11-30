"""Guarded GLB material-factor trial78 over exact exported77 model.
Only upper-roof material baseColorFactor changes; BIN chunk is byte-preserved.
Not an original surface-colour measurement or physical reconstruction.
"""
from pathlib import Path
import copy
import hashlib
import json
import os
import struct

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/roof-tone78'
MATERIAL='primary_canopy_top_finish75'
FACTOR=[1.0,.90,.72,1.0]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_glb(path):
    data=Path(path).read_bytes()
    magic,version,total=struct.unpack_from('<III',data)
    assert (magic,version,total)==(0x46546c67,2,len(data))
    length,kind=struct.unpack_from('<II',data,12)
    assert kind==0x4e4f534a and length%4==0
    doc=json.loads(data[20:20+length])
    tail=data[20+length:]
    blength,btype=struct.unpack_from('<II',tail)
    assert btype==0x004e4942 and blength+8==len(tail)
    return doc,tail


def changed_doc(doc):
    result=copy.deepcopy(doc)
    matches=[m for m in result['materials'] if m['name']==MATERIAL]
    assert len(matches)==1,'Missing exact upper-roof material'
    pbr=matches[0]['pbrMetallicRoughness']
    assert pbr['baseColorFactor']==[1,1,1,1],'Source factor differs from baseline77'
    pbr['baseColorFactor']=FACTOR[:]
    return result


def main():
    target=Path(os.environ.get('TONE78_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():
        raise RuntimeError('Fresh owned tone78 directory required')
    claim=json.loads((OUT/'claim.json').read_text())
    if claim['owner']!='soviet-housing-conversation-video-exterior':
        raise RuntimeError('Tone78 owner changed')
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256']
    for row in claim['before77_models']:assert sha(row['path'])==row['sha256']
    payloads=[]
    for row in claim['before77_models']:
        doc,tail=read_glb(row['path'])
        new=changed_doc(doc)
        text=json.dumps(new,separators=(',',':'),allow_nan=False).encode('utf-8')
        text+=b' '*(-len(text)%4)
        blob=struct.pack('<III',0x46546c67,2,20+len(text)+len(tail))+struct.pack('<II',len(text),0x4e4f534a)+text+tail
        payloads.append((Path(row['path']).name,blob))
    target.mkdir()
    for name,blob in payloads:
        path=target/name
        with path.open('xb') as handle:handle.write(blob)
        print('TONE78_MODEL',str(path),hashlib.sha256(blob).hexdigest(),flush=True)
    for row in claim['before77_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
