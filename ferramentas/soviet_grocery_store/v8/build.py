"""Merge only the entrance raw replacement, retaining old non-target bytes."""
from pathlib import Path
import copy,hashlib,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v8-entrance'
CONTRACT=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
EXPECTED={'Closed dark backing':108,'Entrance worn paint - door_frame':864,'Dusty opaque glazing - painted shelf impression':8,'Old cream notice rectangles':432,'Worn steel rails and grille':108,'Entrance worn paint - lower_panels':324}
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit


def unpack(path):
    data=Path(path).read_bytes()
    if struct.unpack_from('<4sII',data)!=(b'glTF',2,len(data)):raise ValueError('Invalid container')
    n,k=struct.unpack_from('<I4s',data,12)
    if k!=b'JSON' or n%4:raise ValueError('Invalid JSON chunk')
    end=20+n;b,k=struct.unpack_from('<I4s',data,end)
    if k!=b'BIN\0' or b%4 or end+8+b!=len(data):raise ValueError('Only JSON+BIN supported')
    doc=json.loads(data[20:end]);return doc,data[end+8:]


def build(raw,out):
    raw=Path(raw).resolve();raw.relative_to(BASE.resolve())
    out=Path(out).resolve();out.relative_to(BASE.resolve())
    if out.exists():raise FileExistsError('Fresh merge output required')
    baseline=ROOT/CONTRACT['baseline']
    if hashlib.sha256(baseline.read_bytes()).hexdigest()!=CONTRACT['baseline_sha256']:raise RuntimeError('Baseline drift')
    if hashlib.sha256((ROOT/CONTRACT['reference']).read_bytes()).hexdigest()!=CONTRACT['reference_sha256']:raise RuntimeError('Reference drift')
    claim=json.loads((HERE.parent/'ownership.json').read_text(encoding='utf-8'))
    if claim.get('asset_id')!=CONTRACT['asset_id'] or claim.get('status')!='staged_for_review':raise RuntimeError('Ownership no longer permits staging')
    old,binary=unpack(baseline);new,newbinary=unpack(raw)
    a=Audit(baseline);ar=a.run();b=Audit(raw);br=b.run()
    if ar['errors'] or br['errors']:raise ValueError({'baseline':ar['errors'],'raw':br['errors']})
    for d in (old,new):
        if len(d.get('buffers',[]))!=1 or 'uri' in d['buffers'][0]:raise ValueError('Embedded single buffer only')
        if any(k in d for k in ('skins','animations','cameras')):raise ValueError('Unsupported nonstatic payload')
        for node in d['nodes']:
            allowed={'name','mesh','extras'} if d is old else {'name','mesh'}
            if set(node)-allowed:raise ValueError('Expected flat baked nodes: '+node.get('name',''))
            if 'mesh' not in node:raise ValueError('Nonmesh node')
        for acc in d['accessors']:
            if 'sparse' in acc:raise ValueError('Sparse unsupported')
    if any(not n.get('name','').startswith('V8 Entrance ') for n in new['nodes']):raise ValueError('Raw node namespace')
    lo=np.array(CONTRACT['envelope_Zup']['min']);hi=np.array(CONTRACT['envelope_Zup']['max'])
    result=copy.deepcopy(old);packed=bytearray(binary)
    def view(payload,target=None):
        while len(packed)%4:packed.append(0)
        idx=len(result['bufferViews']);v={'buffer':0,'byteOffset':len(packed),'byteLength':len(payload)}
        if target:v['target']=target
        result['bufferViews'].append(v);packed.extend(payload);return idx
    def new_indices(ids):
        flat=np.asarray(ids,dtype='<u4').ravel();v=view(flat.tobytes(),34963);idx=len(result['accessors'])
        result['accessors'].append({'bufferView':v,'componentType':5125,'count':len(flat),'type':'SCALAR'});return idx
    removed={};retained_meshes=[];mesh_remap={}
    for mi,mesh in enumerate(old['meshes']):
        keep=[]
        for p in mesh['primitives']:
            role=old['materials'][p['material']]['name'];q=copy.deepcopy(p)
            if role in EXPECTED:
                xyz=np.array(a.accessor(p['attributes']['POSITION'])[1]);zup=xyz[:,[0,2,1]]*np.array([1,-1,1]);ids=np.array(a.accessor(p['indices'])[1],dtype=np.uint32).reshape(-1,3)
                chosen=((zup>=lo)&(zup<=hi)).all(1)[ids].all(1)
                removed[role]=removed.get(role,0)+int(chosen.sum())
                if chosen.all():continue
                if chosen.any():q['indices']=new_indices(ids[~chosen])
            keep.append(q)
        if keep:
            mesh_remap[mi]=len(retained_meshes);m=copy.deepcopy(mesh);m['primitives']=keep;retained_meshes.append(m)
    if removed!=EXPECTED:raise RuntimeError('Selection drift: '+repr(removed))
    result['meshes']=retained_meshes
    nodes=[];node_remap={}
    for i,n in enumerate(old['nodes']):
        if n['mesh'] in mesh_remap:
            q=copy.deepcopy(n);q['mesh']=mesh_remap[n['mesh']];node_remap[i]=len(nodes);nodes.append(q)
    result['nodes']=nodes
    for scene in result['scenes']:scene['nodes']=[node_remap[i] for i in scene['nodes'] if i in node_remap]
    while len(packed)%4:packed.append(0)
    binary_offset=len(packed);packed.extend(newbinary)
    counts={k:len(result.get(k,[])) for k in ('bufferViews','accessors','samplers','images','textures','materials','meshes','nodes')}
    for v in new['bufferViews']:
        if v.get('buffer',0)!=0:raise ValueError('Raw external buffer')
        q=copy.deepcopy(v);q['buffer']=0;q['byteOffset']=binary_offset+q.get('byteOffset',0);result['bufferViews'].append(q)
    for acc in new['accessors']:
        q=copy.deepcopy(acc);q['bufferView']+=counts['bufferViews'];result['accessors'].append(q)
    result.setdefault('samplers',[]).extend(copy.deepcopy(new.get('samplers',[])))
    for image in new.get('images',[]):
        q=copy.deepcopy(image)
        if 'uri' in q:raise ValueError('Raw unembedded image')
        q['bufferView']+=counts['bufferViews'];result.setdefault('images',[]).append(q)
    for tex in new.get('textures',[]):
        q=copy.deepcopy(tex)
        if 'extensions' in q:raise ValueError('Compressed texture unsupported')
        q['source']+=counts['images']
        if 'sampler' in q:q['sampler']+=counts['samplers']
        result.setdefault('textures',[]).append(q)
    def remap_material(obj):
        if isinstance(obj,dict):
            for key,value in obj.items():
                if key.endswith('Texture') and isinstance(value,dict) and 'index' in value:value['index']+=counts['textures']
                remap_material(value)
        elif isinstance(obj,list):
            for value in obj:remap_material(value)
    for material in new['materials']:
        q=copy.deepcopy(material);remap_material(q);result['materials'].append(q)
    for mesh in new['meshes']:
        q=copy.deepcopy(mesh)
        for p in q['primitives']:
            if any(k in p for k in ('extensions','targets')):raise ValueError('Unsupported raw primitive')
            p['attributes']={k:v+counts['accessors'] for k,v in p['attributes'].items()}
            p['indices']+=counts['accessors'];p['material']+=counts['materials']
        result['meshes'].append(q)
    for node in new['nodes']:
        q=copy.deepcopy(node);q['mesh']+=counts['meshes'];result['nodes'].append(q)
    added_nodes=list(range(counts['nodes'],len(result['nodes'])))
    result['scenes'][result.get('scene',0)]['nodes'].extend(added_nodes)
    for key in ('extensionsUsed','extensionsRequired'):
        names=sorted(set(old.get(key,[]))|set(new.get(key,[])))
        if names:result[key]=names
    result['buffers'][0]['byteLength']=len(packed)
    text=json.dumps(result,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4);packed+=b'\0'*(-len(packed)%4)
    data=struct.pack('<4sII',b'glTF',2,len(text)+len(packed)+28)+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(packed),b'BIN\0')+packed
    out.mkdir(parents=True);model=out/'soviet_grocery_store_v8.glb'
    with model.open('xb') as f:f.write(data)
    audit=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
    if audit['errors']:raise RuntimeError(audit['errors'])
    meta={'id':'soviet_grocery_store_v8','label':'Mercearia — construção da entrada v8','sha256':hashlib.sha256(data).hexdigest(),**audit['statistics'],'render_mesh_instances':sum(len(result['meshes'][n['mesh']]['primitives']) for n in result['nodes']),'baseline_sha256':CONTRACT['baseline_sha256'],'raw':raw.relative_to(ROOT).as_posix(),'raw_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'removed_triangles':removed,'human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized','scope':CONTRACT['scope'],'method':'Local script-authored entrance geometry and original raster maps, merged into preserved exterior. Cosmetic glazing, not an authored interior.'}
    model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V8_RAW',str(BASE/'raw-c/entrance.glb')),os.environ.get('GROCERY_V8_OUT',str(BASE/'candidate-c')))
