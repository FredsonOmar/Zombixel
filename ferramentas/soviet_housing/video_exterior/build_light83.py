"""Exact GLB emission-strength trial83, no geometry or global-light edits."""
from pathlib import Path
import copy,hashlib,json,os,struct
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-65/bulb-light83'
STRENGTH=90
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read(path):
    data=Path(path).read_bytes();assert struct.unpack_from('<III',data)==(0x46546c67,2,len(data))
    n,k=struct.unpack_from('<II',data,12);assert k==0x4e4f534a and n%4==0
    doc=json.loads(data[20:20+n]);tail=data[20+n:]
    size,k=struct.unpack_from('<II',tail);assert k==0x004e4942 and size+8==len(tail) and size%4==0
    return doc,tail


def changed(before):
    doc=copy.deepcopy(before)
    rows=[m for m in doc['materials'] if m['name']=='primary_lamp81_bulb'];assert len(rows)==1
    ext=rows[0]['extensions']['KHR_materials_emissive_strength'];assert ext['emissiveStrength']==30
    ext['emissiveStrength']=STRENGTH
    return doc


def main():
    target=Path(os.environ.get('LIGHT83_OUT',str(OUT/'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target==OUT.resolve() or target.exists():raise RuntimeError('Fresh owned83 target required')
    claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
    assert sha('C:/Projects/regression-automation/state/STOP')==claim['STOP_sha256'];assert sha(claim['top_approval'])==claim['top_approval_sha256']
    assert sha(claim['previous_delivery'])==claim['previous_delivery_sha256']
    payloads=[]
    for row in claim['before82_models']:
        assert sha(row['path'])==row['sha256'];doc,tail=read(row['path']);doc=changed(doc)
        text=json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8');text+=b' '*(-len(text)%4)
        data=struct.pack('<III',0x46546c67,2,20+len(text)+len(tail))+struct.pack('<II',len(text),0x4e4f534a)+text+tail
        payloads.append((Path(row['path']).name,data))
    target.mkdir()
    for name,data in payloads:
        p=target/name
        with p.open('xb') as f:f.write(data)
        print('LIGHT83_MODEL',p,sha(p),flush=True)
    for row in claim['before82_models']:assert sha(row['path'])==row['sha256']


if __name__=='__main__':main()
