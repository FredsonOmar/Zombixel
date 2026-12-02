"""Read-only resource audit: python validate_resources.py MODEL.glb EXPECTED_SHA256.
The legacy no-argument path retains its historical baseline hash.
"""
import hashlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('forest_validate', ROOT/'ferramentas/forest_lookout_tower/validate.py')
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
target = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'output/timber-mine-entrance/entrance_a.glb'
sources_path = ROOT/'output/timber-mine-entrance/sources.json'
prov_path = ROOT/'assets/residential_quality/PROVENANCE.json'
expected = sys.argv[2] if len(sys.argv)>2 else '9edfc30b07081e74c7b7cef5233c8bbb800604e188743802644f7213926d028b'
assert len(expected)==64 and all(c in '0123456789abcdef' for c in expected)
raw = target.read_bytes(); a = v.Audit(raw); d = a.doc
result = {'target_sha256':hashlib.sha256(raw).hexdigest(), 'expected_sha256':expected, 'defects':[]}
def defect(message): result['defects'].append(message)
if result['target_sha256'] != expected: defect('Target hash differs from requested baseline')
try: result['strict_resource_audit'] = v.check(target, [sources_path, prov_path])
except Exception as e: result['strict_resource_audit'] = {'status':'fail','error':repr(e)}; defect('Strict resource audit failed: '+repr(e))
sources = json.loads(sources_path.read_text(encoding='utf8')); prov = json.loads(prov_path.read_text(encoding='utf8'))
assets = {x['asset_id']:x for x in prov['assets']}; records = {}; checked = []
for s in sources:
    key=(s['asset_id'],s['role']); records[key]=s
    p=(ROOT/s['path']).resolve()
    try:
        p.relative_to(ROOT)
        b=p.read_bytes(); meta=assets[key[0]]['maps'][key[1]]
        errors=[]
        for k in ['path','url','bytes','sha256','official_md5','decoded_format','decoded_mode','width','height','runtime_channel']:
            if s.get(k)!=meta.get(k): errors.append('manifest mismatch '+k)
        if s.get('license') != assets[key[0]].get('license') or s.get('source') != assets[key[0]].get('asset_page'): errors.append('license/source mismatch')
        if len(b)!=s['bytes'] or hashlib.sha256(b).hexdigest()!=s['sha256'] or hashlib.md5(b).hexdigest()!=s['official_md5']: errors.append('file hash/size mismatch')
        with Image.open(io.BytesIO(b)) as im:
            im.load()
            if [im.format,im.mode,im.width,im.height] != [s['decoded_format'],s['decoded_mode'],s['width'],s['height']]: errors.append('decoded metadata mismatch')
        if prov['factory_texture_roles'].get(s['path'])!=s['role']: errors.append('factory role mismatch')
    except Exception as e: errors=[repr(e)]
    checked.append({'asset_id':key[0], 'role':key[1], 'path':s['path'], 'errors':errors})
    for err in errors: defect(str(key)+': '+err)
result['source_records']=checked
# Resolve actual material slots, proving unmodified image bytes or packed roughness pixels.
slots=[]
for material in d.get('materials',[]):
    name=material.get('name'); pbr=material.get('pbrMetallicRoughness',{})
    for label,slot,role in [('baseColor',pbr.get('baseColorTexture'),'diffuse'),('normal',material.get('normalTexture'),'normal_opengl'),('metallicRoughness',pbr.get('metallicRoughnessTexture'),'roughness')]:
        if slot is None: continue
        tex=d['textures'][slot['index']]; image=d['images'][tex['source']]; _,payload=a.view(image['bufferView']); digest=hashlib.sha256(payload).hexdigest()
        row={'material':name,'slot':label,'embedded_image':image.get('name'),'sha256':digest}; source=records.get((name,role))
        if source is None: row['status']='unmatched source'; defect(str(row))
        elif role != 'roughness':
            row['status']='byte-identical' if digest==source['sha256'] else 'mismatch'
            if row['status']=='mismatch': defect(str(row))
        else:
            with Image.open(io.BytesIO(payload)) as im, Image.open(ROOT/source['path']) as original:
                im.load(); original.load(); packed=np.asarray(im.convert('RGB')); rough=np.asarray(original.convert('RGB'))[:,:,0]
                row['packed_mode']=im.mode; row['green_matches_source_red']=bool(np.array_equal(packed[:,:,1],rough)); row['blue_unique']=np.unique(packed[:,:,2]).tolist(); row['red_unique']=np.unique(packed[:,:,0]).tolist()
                row['status']='pixel-verified packed roughness' if row['green_matches_source_red'] else 'roughness mismatch'
                if not row['green_matches_source_red']: defect(str(row))
        slots.append(row)
result['material_slots']=slots
# Transform every position of every reachable scene mesh; count instances rather than unique mesh definitions.
def transform(node):
    if 'matrix' in node: return np.array(node['matrix'],float).reshape((4,4),order='F')
    x,y,z,w=node.get('rotation',[0,0,0,1]); q=np.array([x,y,z,w],float); q=q/np.linalg.norm(q); x,y,z,w=q
    m=np.eye(4); m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]) @ np.diag(node.get('scale',[1,1,1])); m[:3,3]=node.get('translation',[0,0,0]); return m
bounds=[]; totals={'mesh_instances':0,'primitives':0,'vertices':0,'triangles':0}; visited=set()
def walk(i,parent):
    if i in visited: raise ValueError('repeated node')
    visited.add(i); n=d['nodes'][i]; m=parent@transform(n)
    if 'mesh' in n:
        totals['mesh_instances']+=1
        for pr in d['meshes'][n['mesh']]['primitives']:
            _,p=a.accessor(pr['attributes']['POSITION']); w=np.column_stack((p,np.ones(len(p))))@m.T; bounds.append(w[:,:3]); totals['vertices']+=len(p); totals['primitives']+=1
            totals['triangles'] += (a.accessor(pr['indices'])[1].size if 'indices' in pr else len(p))//3
    for c in n.get('children',[]): walk(c,m)
for i in d['scenes'][d.get('scene',0)]['nodes']: walk(i,np.eye(4))
p=np.concatenate(bounds); lo=p.min(axis=0); hi=p.max(axis=0)
result['inventory']={'nodes_in_scene':len(visited),'meshes_defined':len(d['meshes']),'materials_defined':len(d.get('materials',[])),'images_defined':len(d.get('images',[])),'textures_defined':len(d.get('textures',[])),**totals,'world_bounds_min':lo.tolist(),'world_bounds_max':hi.tolist(),'world_bounds_size':(hi-lo).tolist(),'units':'glTF units; physical scale not independently established'}
result['limitations']=['Strict validator is a supported subset, not full glTF conformance.', 'Source metadata and local hashes checked, not independently verified online; embedded roughness pixel comparison proves channel relation, not historical derivation.', 'No Godot import, rendering, structural or visual acceptance.', 'Bounds use all POSITION vertices of reachable mesh instances; not collision bounds.']
result['status']='pass' if not result['defects'] else 'fail'
out=ROOT/'output/timber-mine-entrance/resource_validation.json'; out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8')
print(json.dumps(result,indent=2,allow_nan=False)); sys.exit(bool(result['defects']))
