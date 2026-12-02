"""Remove only the discrete blue scrawl mesh, preserving other actual bytes."""
from pathlib import Path
import copy
import hashlib
import json
import os
import struct
import sys
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v5-no-blue'
SOURCE=ROOT/'output/soviet-grocery-store/v4-localized-finish/candidate-d/soviet_grocery_store_v4.glb'
EXPECTED='f48b55b60dfa3d35284121b7afe946a0881e625dbec41cbb86ae37c7055fbc0d'
ROLE='Generic blue grey faded scrawl'

def unpack(raw):
    if struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('GLB header')
    n,kind=struct.unpack_from('<I4s',raw,12)
    if kind!=b'JSON':raise ValueError('JSON chunk')
    doc=json.loads(raw[20:20+n]);length,kind=struct.unpack_from('<I4s',raw,20+n)
    if kind!=b'BIN\x00':raise ValueError('BIN chunk')
    return doc,raw[28+n:28+n+length]


def build(out):
    out=Path(out).resolve();out.relative_to(BASE.resolve())
    if out.exists():raise FileExistsError('Fresh target required')
    raw=SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EXPECTED:raise RuntimeError('Current v4 changed')
    doc,binary=unpack(raw)
    roles=[i for i,m in enumerate(doc['materials']) if m['name']==ROLE]
    if len(roles)!=1:raise RuntimeError('Blue role ambiguous')
    material=roles[0]
    targets=[i for i,m in enumerate(doc['meshes']) if any(p['material']==material for p in m['primitives'])]
    if len(targets)!=1:raise RuntimeError('Blue mesh ambiguous')
    mesh=targets[0]
    if len(doc['meshes'][mesh]['primitives'])!=1:raise RuntimeError('Blue mesh has other roles')
    node_ids=[i for i,n in enumerate(doc['nodes']) if n.get('mesh')==mesh]
    if len(node_ids)!=1 or set(doc['nodes'][node_ids[0]])!={'mesh','name'}:raise RuntimeError('Unexpected node hierarchy')
    node=node_ids[0]
    if any('children' in n for n in doc['nodes']):raise RuntimeError('Hierarchy requires a different remapper')
    primitive=doc['meshes'][mesh]['primitives'][0]
    removed_accessors=set(primitive['attributes'].values())|{primitive['indices']}
    remaining_refs={i for mi,m in enumerate(doc['meshes']) if mi!=mesh for p in m['primitives'] for i in (*p['attributes'].values(),p['indices'])}
    if removed_accessors&remaining_refs:raise RuntimeError('Shared accessors; refuse broad delete')
    removed_views={doc['accessors'][i]['bufferView'] for i in removed_accessors}
    keep_accessors={i for i in range(len(doc['accessors'])) if i not in removed_accessors}
    if any(doc['accessors'][i]['bufferView'] in removed_views for i in keep_accessors):raise RuntimeError('Shared geometry view')
    if any(im['bufferView'] in removed_views for im in doc['images']):raise RuntimeError('Image overlaps removed mesh')
    removed_triangles=doc['accessors'][primitive['indices']]['count']//3
    result=copy.deepcopy(doc)
    result['meshes']=[m for i,m in enumerate(result['meshes']) if i!=mesh]
    result['nodes']=[n for i,n in enumerate(result['nodes']) if i!=node]
    result['materials']=[m for i,m in enumerate(result['materials']) if i!=material]
    for n in result['nodes']:n['mesh']-=int(n['mesh']>mesh)
    for scene in result['scenes']:scene['nodes']=[i-int(i>node) for i in scene['nodes'] if i!=node]
    acc_map={old:new for new,old in enumerate(sorted(keep_accessors))}
    view_map={old:new for new,old in enumerate(i for i in range(len(doc['bufferViews'])) if i not in removed_views)}
    for m in result['meshes']:
        for p in m['primitives']:
            p['attributes']={k:acc_map[v] for k,v in p['attributes'].items()}
            p['indices']=acc_map[p['indices']];p['material']-=int(p['material']>material)
    result['accessors']=[a for i,a in enumerate(result['accessors']) if i in keep_accessors]
    for a in result['accessors']:a['bufferView']=view_map[a['bufferView']]
    for image in result['images']:image['bufferView']=view_map[image['bufferView']]
    packed=bytearray();views=[]
    for i,view in enumerate(doc['bufferViews']):
        if i in removed_views:continue
        payload=binary[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]
        while len(packed)%4:packed.append(0)
        new=copy.deepcopy(view);new['byteOffset']=len(packed);packed.extend(payload);views.append(new)
    result['bufferViews']=views;result['buffers'][0]['byteLength']=len(packed)
    text=json.dumps(result,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4)
    packed+=b'\0'*(-len(packed)%4)
    output=struct.pack('<4sII',b'glTF',2,28+len(text)+len(packed))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(packed),b'BIN\0')+packed
    out.mkdir(parents=True)
    path=out/'soviet_grocery_store_v5.glb'
    with path.open('xb') as f:f.write(output)
    sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
    from validate import Audit
    audit=Audit(path).run()
    (out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    if audit['errors']:raise RuntimeError(audit['errors'])
    metadata={'id':'soviet_grocery_store_v5','label':'Mercearia — sem rabisco azul','sha256':hashlib.sha256(output).hexdigest(),**audit['statistics'],'baseline_sha256':EXPECTED,'change':'Remove only the discrete blue scrawl mesh on the visible left wall, as requested by the user. Plaster and every unrelated mesh/material/image unchanged.','removed_triangles':removed_triangles,'removed_role':ROLE,'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','method':'Local exact GLB component subtraction; no generator, repainting or paid services.'}
    path.with_suffix('.asset.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(metadata,ensure_ascii=False))

if __name__=='__main__':build(os.environ.get('GROCERY_V5_OUT',str(BASE/'candidate')))
