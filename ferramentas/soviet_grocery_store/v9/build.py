"""Thin optical glass only; preserve BIN and all unrelated exterior resources."""
from pathlib import Path
import copy,hashlib,json,os,struct,sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v9-glass'
CONTRACT=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def build(out):
    out=Path(out).resolve();out.relative_to(BASE.resolve())
    if out.exists():raise FileExistsError('Fresh glass candidate required')
    source=ROOT/CONTRACT['baseline'];raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CONTRACT['baseline_sha256']:raise RuntimeError('Current baseline drift')
    a=Audit(source);report=a.run()
    if report['errors']:raise RuntimeError(report['errors'])
    if struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('Invalid GLB')
    n,kind=struct.unpack_from('<I4s',raw,12);tail=raw[20+n:]
    if kind!=b'JSON' or tail[4:8]!=b'BIN\0':raise ValueError('Expected JSON plus BIN')
    doc=copy.deepcopy(a.doc)
    targets=[i for i,m in enumerate(doc['materials']) if m['name']==CONTRACT['glass_material']]
    if len(targets)!=1:raise ValueError('Ambiguous dedicated entrance glass material')
    mi=targets[0];users=[n for n in doc['nodes'] if any(p['material']==mi for p in doc['meshes'][n['mesh']]['primitives'])]
    if len(users)!=6 or any(not n['name'].startswith('V8 Entrance ') or 'glazing' not in n['name'] for n in users):raise ValueError('Glass material users changed')
    m=doc['materials'][mi];g=CONTRACT['glass'];m['name']='V9 Entrance clear optical glass'
    m['pbrMetallicRoughness']={'baseColorFactor':g['baseColorFactor'],'metallicFactor':g['metallicFactor'],'roughnessFactor':g['roughnessFactor']}
    m['alphaMode']='OPAQUE';m['doubleSided']=True
    m['extensions']={'KHR_materials_transmission':{'transmissionFactor':g['transmissionFactor']},'KHR_materials_ior':{'ior':g['ior']}}
    nodes=[i for i,n in enumerate(doc['nodes']) if n['name']==CONTRACT['remove_node']]
    if len(nodes)!=1:raise ValueError('Backing node ambiguous')
    ni=nodes[0];mesh=doc['nodes'][ni]['mesh']
    if set(doc['nodes'][ni])!={'name','mesh'} or sum(n.get('mesh')==mesh for n in doc['nodes'])!=1:raise ValueError('Backing shared or transformed')
    faces=sum(doc['accessors'][p['indices']]['count']//3 for p in doc['meshes'][mesh]['primitives'])
    if faces!=12:raise ValueError('Unexpected backing topology')
    if any('children' in n for n in doc['nodes']):raise ValueError('Unsupported hierarchy')
    del doc['nodes'][ni];del doc['meshes'][mesh]
    for node in doc['nodes']:
        if node['mesh']>mesh:node['mesh']-=1
    for scene in doc['scenes']:scene['nodes']=[i-1 if i>ni else i for i in scene['nodes'] if i!=ni]
    doc['extensionsUsed']=sorted(set(doc.get('extensionsUsed',[]))|{'KHR_materials_transmission','KHR_materials_ior'})
    doc['extensionsRequired']=sorted(set(doc.get('extensionsRequired',[]))|{'KHR_materials_transmission'})
    text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4)
    data=struct.pack('<4sII',b'glTF',2,20+len(text)+len(tail))+struct.pack('<I4s',len(text),b'JSON')+text+tail
    out.mkdir(parents=True);path=out/'soviet_grocery_store_v9.glb'
    with path.open('xb') as f:f.write(data)
    audited=Audit(path).run();(out/'glb-audit.json').write_text(json.dumps(audited,indent=2)+'\n',encoding='utf-8')
    if audited['errors']:raise RuntimeError(audited['errors'])
    meta={'id':'soviet_grocery_store_v9','label':'Mercearia — vidro transparente da entrada','sha256':hashlib.sha256(data).hexdigest(),**audited['statistics'],'render_mesh_instances':sum(len(doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes']),'baseline_sha256':CONTRACT['baseline_sha256'],'scope':CONTRACT['scope'],'removed_backing_triangles':faces,'glass_panes':len(users),'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','limitations':'Thin optical transmission requires glTF transmission support. Empty existing shell, no modeled interior; fixed glass, no breakage or interactive mechanism. Old opaque bitmap remains unused in historical BIN, not consumed by glass.'}
    path.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V9_OUT',str(BASE/'candidate')))
