from pathlib import Path
import importlib.util,json,hashlib
R=Path(__file__).resolve().parents[2]; model=R/'assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb'; out=R/'output/pedestrian-footbridge'; out.mkdir(parents=True,exist_ok=True)
s=importlib.util.spec_from_file_location('audit',R/'ferramentas/hospital_corridors/validate.py'); a=importlib.util.module_from_spec(s); s.loader.exec_module(a)
r=a.Audit(model).run(); (out/'validation.json').write_text(json.dumps(r,indent=2),encoding='utf8'); print(json.dumps(r,indent=2)); assert not r['errors']; assert r['metrics']['degenerate_triangles']==0; assert all(i['decoded'] for i in r['metrics']['images'])
m=json.loads(model.with_suffix('.asset.json').read_text(encoding='utf8')); assert hashlib.sha256(model.read_bytes()).hexdigest()==m['sha256']; assert r['metrics']['meshes']==m['meshes']; assert r['metrics']['triangles']==m['triangles'];
for x in m['sources']: assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256']
doc,_,_=a.load_glb(model)
for mesh in doc['meshes']:
 for p in mesh['primitives']: assert {'POSITION','NORMAL','TANGENT','TEXCOORD_0'} <= p['attributes'].keys()
print('PASS hashes, counts, attributes')
