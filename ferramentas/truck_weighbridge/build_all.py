"""Two clean staging builds, validation and conditional proven tangent repair."""
import hashlib, importlib.util, json, os, struct, subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent; S=R/'output/truck-weighbridge/staging'
sha=lambda b:hashlib.sha256(b).hexdigest()
def guard():
 c=json.loads((H/'ownership.json').read_text(encoding='utf8')); p=json.loads((H/'production.json').read_text(encoding='utf8'))
 assert c['asset_id']=='truck_weighbridge' and c['owner']=='fuel-market-urban-industrial-follow-on' and c['status'] in ('reserved','visual_resource_delivered_human_engine_integration_pending') and sha(c['token'].encode())=='b5e7dcae7d9aa9bcb19278edafb7cd25de3d3d756e77e227c90669b24d429b20' and p['asset_id']==c['asset_id'] and p['owner']==c['owner'] and p['claim']=='ferramentas/truck_weighbridge/ownership.json'
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
valid=load('valid',R/'ferramentas/fuel_station/validate.py'); tang=load('tang',R/'ferramentas/structure_completion_batch/tangent_check.py')
def fix(src,dst):
 guard(); raw=src.read_bytes(); a=valid.Audit(src); v=a.run(); t=tang.audit_tangent_basis(a); assert not v['errors'] and not v['warnings'],v
 b=bytearray(raw); repaired=False
 if not t['passed']:
  assert t['checked_corners'] and t['bad_corners']==t['checked_corners'] and t['uv_degenerate_triangles']==0 and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0,t
  base=28+struct.unpack_from('<I',b,12)[0]
  for i in {q['attributes']['TANGENT'] for m in a.doc['meshes'] for q in m['primitives']}:
   ac=a.doc['accessors'][i]; view=a.doc['bufferViews'][ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4' and view['buffer']==0 and 'sparse' not in ac
   for n in range(ac['count']):
    pos=base+view.get('byteOffset',0)+ac.get('byteOffset',0)+n*view.get('byteStride',16)+12; w=struct.unpack_from('<f',b,pos)[0]; assert abs(w)==1; struct.pack_into('<f',b,pos,-w)
  repaired=True
 guard(); dst.write_bytes(b); a=valid.Audit(dst); check=a.run(); after=tang.audit_tangent_basis(a); assert not check['errors'] and not check['warnings'] and after['passed'],(check,after)
 (S/(dst.stem+'.repair.json')).write_text(json.dumps({'raw_sha256':sha(raw),'fixed_sha256':sha(b),'raw_tangent':t,'fixed_tangent':after,'repaired_uniform_inverted_w':repaired},indent=2)+'\n',encoding='utf8'); return check
if __name__=='__main__':
 guard(); prov=json.loads((R/'assets/residential_quality/textures/dirty_concrete/PROVENANCE.json').read_text(encoding='utf8')); assert prov['license']=='CC0-1.0' and prov['asset_page']=='https://polyhaven.com/a/dirty_concrete'
 for row in prov['files']: assert sha((R/row['path']).read_bytes())==row['sha256']
 S.mkdir(parents=True,exist_ok=True); hashes=[]
 for x in ('a','b'):
  guard(); raw=S/f'raw-{x}.glb'; out=S/f'final-{x}.glb'; env=os.environ.copy(); env['WEIGHBRIDGE_STAGE']=str(raw)
  r=subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(H/'build.py')],cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT); guard(); (S/f'build-{x}.log').write_bytes(r.stdout); assert r.returncode==0,r.stdout.decode('utf8',errors='replace')
  check=fix(raw,out); hashes.append(sha(out.read_bytes()))
 assert hashes[0]==hashes[1],hashes
 meta={'asset_id':'truck_weighbridge','sha256':hashes[1],'meshes':check['statistics']['meshes'],'triangles':check['statistics']['triangles'],'sources':[{'path':row['path'],'sha256':row['sha256'],'source':prov['asset_page'],'license':prov['license'],'role':row['role']} for row in prov['files']],'license':'original locally scripted geometry; concrete PBR CC0-1.0; analytic painted steel','method':'Mixar/bpy scripted geometry','dimensions_m_z_up':[16,4.67,1.37],'scope':'Low segmented deck, two solid ramps, longitudinal support, outside-lane guides and blank pedestal; artistic dimensions; no engineering certification.'}
 guard(); (S/'final-b.asset.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
 (R/'output/truck-weighbridge/repeatability.json').write_text(json.dumps({'identical':True,'sha256':hashes[1],'build_script_sha256':sha((H/'build.py').read_bytes()),'pipeline_sha256':sha(Path(__file__).read_bytes()),'files':['output/truck-weighbridge/staging/final-a.glb','output/truck-weighbridge/staging/final-b.glb']},indent=2)+'\n',encoding='utf8'); print('two identical fresh builds',hashes[0])
