"""Replace only sign geometry; all other model/material/image bytes retained."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import os
import struct
import sys
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v6-reference-sign'
SOURCE=ROOT/'output/soviet-grocery-store/v5-no-blue/candidate/soviet_grocery_store_v5.glb'
EXPECTED='27a815fd0dc52d61be28c053dc49b4b0a4ed93da0bc7396ff984adeff11b1544'
spec=importlib.util.spec_from_file_location('grocery_v5_container',ROOT/'ferramentas/soviet_grocery_store/v5/build.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)


def build(out,raw_dir):
    out=Path(out).resolve();out.relative_to(BASE.resolve())
    if out.exists():raise FileExistsError(out)
    source=SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest()!=EXPECTED:raise RuntimeError('v5 changed')
    doc,oldbin=helper.unpack(source)
    raw_path=Path(raw_dir).resolve()/'reference_sign.glb';raw_path.relative_to(BASE.resolve())
    sign,newbin=helper.unpack(raw_path.read_bytes())
    if len(sign['meshes'])!=1 or len(sign['nodes'])!=1 or any(k in sign['nodes'][0] for k in ('matrix','translation','rotation','scale')):raise ValueError('Sign is not baked single-mesh geometry')
    targets=[i for i,m in enumerate(doc['meshes']) if any(doc['materials'][p['material']]['name']=='Weathered ivory raised letters' for p in m['primitives'])]
    if len(targets)!=1:raise ValueError('Sign role ambiguous')
    target=targets[0];oldp=doc['meshes'][target]['primitives'][0]
    removed_acc=set(oldp['attributes'].values())|{oldp['indices']}
    used_other={i for j,m in enumerate(doc['meshes']) if j!=target for p in m['primitives'] for i in (*p['attributes'].values(),p['indices'])}
    if removed_acc&used_other:raise ValueError('Sign shares accessor data')
    removed_views={doc['accessors'][i]['bufferView'] for i in removed_acc}
    if any(doc['accessors'][i]['bufferView'] in removed_views for i in used_other):raise ValueError('Sign shares resource views')
    result=copy.deepcopy(doc)
    accmap={old:new for new,old in enumerate(i for i in range(len(doc['accessors'])) if i not in removed_acc)}
    viewmap={old:new for new,old in enumerate(i for i in range(len(doc['bufferViews'])) if i not in removed_views)}
    packed=bytearray();views=[]
    for i,v in enumerate(doc['bufferViews']):
        if i in removed_views:continue
        payload=oldbin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        while len(packed)%4:packed.append(0)
        new=copy.deepcopy(v);new['byteOffset']=len(packed);packed.extend(payload);views.append(new)
    result['accessors']=[copy.deepcopy(a) for i,a in enumerate(doc['accessors']) if i not in removed_acc]
    for a in result['accessors']:a['bufferView']=viewmap[a['bufferView']]
    for i,m in enumerate(result['meshes']):
        if i==target:continue
        for p in m['primitives']:
            p['attributes']={k:accmap[v] for k,v in p['attributes'].items()};p['indices']=accmap[p['indices']]
    for im in result['images']:im['bufferView']=viewmap[im['bufferView']]
    sign_view_start=len(views);sign_acc_start=len(result['accessors'])
    for v in sign['bufferViews']:
        payload=newbin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        while len(packed)%4:packed.append(0)
        new=copy.deepcopy(v);new['byteOffset']=len(packed);packed.extend(payload);views.append(new)
    for a in sign['accessors']:
        new=copy.deepcopy(a);new['bufferView']+=sign_view_start;result['accessors'].append(new)
    newmesh=copy.deepcopy(sign['meshes'][0])
    for p in newmesh['primitives']:
        p['attributes']={k:v+sign_acc_start for k,v in p['attributes'].items()}
        p['indices']+=sign_acc_start;p['material']=oldp['material']
    newmesh['name']='Reference raised Cyrillic sign ПРОДУКТЫ'
    result['meshes'][target]=newmesh
    for n in result['nodes']:
        if n.get('mesh')==target:n['extras']={'sign_text':'ПРОДУКТЫ','sign_language':'ru','source':'User explicitly requested original reference lettering; overrides English default for this sign.'}
    result['bufferViews']=views;result['buffers'][0]['byteLength']=len(packed)
    text=json.dumps(result,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4)
    packed+=b'\0'*(-len(packed)%4)
    output=struct.pack('<4sII',b'glTF',2,28+len(text)+len(packed))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(packed),b'BIN\0')+packed
    out.mkdir(parents=True);model=out/'soviet_grocery_store_v6.glb'
    with model.open('xb') as f:f.write(output)
    sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
    from validate import Audit
    report=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if report['errors']:raise RuntimeError(report['errors'])
    meta={'id':'soviet_grocery_store_v6','label':'Mercearia — letreiro da referência','sha256':hashlib.sha256(output).hexdigest(),**report['statistics'],'text':'ПРОДУКТЫ','baseline_sha256':EXPECTED,'scope':'Only raised sign geometry replaced. All other components, materials/images and blue-scrawl removal preserved exactly. User explicitly requested Cyrillic reference lettering. Typeface and dimensions are approximated from visible photo.','human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','method':'Local extruded font geometry, exact component-only GLB merge; no external generation or credits.'}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(meta,ensure_ascii=False))

if __name__=='__main__':build(os.environ.get('GROCERY_V6_OUT',str(BASE/'candidate-b')),os.environ.get('GROCERY_V6_RAW',str(BASE/'raw-b')))
