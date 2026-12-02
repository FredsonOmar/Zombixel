"""Build two fresh GLBs only in staging and repair proven inverted W."""
import hashlib, json, os, struct, subprocess, sys
from pathlib import Path
import audit_export as audit
R=Path(__file__).resolve().parents[2]; H=Path(__file__).resolve().parent; S=R/'output/bulk-material-storage-bays/staging'
sha=lambda b:hashlib.sha256(b).hexdigest()
def guard():
 audit.ownership(); c=json.loads((H/'ownership.json').read_text()); assert sha(c['token'].encode())=='00ad8b3d645d16de086cb476a602cd80608be3d7826430e79c9829926aa8b30a'
def repair(src,dst):
 guard(); valid=audit.load('valid',R/'ferramentas/fuel_station/validate.py'); tang=audit.load('tan',R/'ferramentas/structure_completion_batch/tangent_check.py'); raw=src.read_bytes(); a=valid.Audit(src); v=a.run(); t=tang.audit_tangent_basis(a)
 assert not v['errors'] and not v['warnings'] and t['checked_corners'] and t['bad_corners']==t['checked_corners'] and t['uv_degenerate_triangles']==0 and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0,(v,t)
 b=bytearray(raw); base=28+struct.unpack_from('<I',b,12)[0]
 for i in {q['attributes']['TANGENT'] for m in a.doc['meshes'] for q in m['primitives']}:
  ac=a.doc['accessors'][i]; view=a.doc['bufferViews'][ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4' and view['buffer']==0 and 'sparse' not in ac
  for n in range(ac['count']):
   pos=base+view.get('byteOffset',0)+ac.get('byteOffset',0)+n*view.get('byteStride',16)+12; w=struct.unpack_from('<f',b,pos)[0]; assert abs(w)==1; struct.pack_into('<f',b,pos,-w)
 dst.write_bytes(b); aa=valid.Audit(dst); check=aa.run(); after=tang.audit_tangent_basis(aa); assert not check['errors'] and not check['warnings'] and after['passed']
 (S/(dst.stem+'.repair.json')).write_text(json.dumps({'raw_sha256':sha(raw),'fixed_sha256':sha(b),'raw_tangent':t,'fixed_tangent':after,'method':'Flip W only after proving uniform inverted handedness, nondegenerate UV and aligned XYZ'},indent=2))
 return check
if __name__=='__main__':
 guard(); S.mkdir(parents=True,exist_ok=True); hashes=[]
 for x in ('a','b'):
  guard(); raw=S/f'raw-{x}.glb'; out=S/f'final-{x}.glb'; env=os.environ.copy();env['BULK_STAGE']=str(raw)
  r=subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(H/'build.py')],cwd=R,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT); (S/f'build-{x}.log').write_bytes(r.stdout); assert r.returncode==0
  check=repair(raw,out); hashes.append(sha(out.read_bytes()))
 assert hashes[0]==hashes[1],hashes
 files=[R/f'assets/residential_quality/textures/dirty_concrete/dirty_concrete_{s}_1k.jpg' for s in ('diff','rough','nor_gl')]
 meta={'asset_id':'bulk_material_storage_bays','sha256':hashes[1],'meshes':check['statistics']['meshes'],'triangles':check['statistics']['triangles'],'sources':[{'path':f.relative_to(R).as_posix(),'sha256':sha(f.read_bytes()),'source':'https://polyhaven.com/a/dirty_concrete','license':'CC0-1.0'} for f in files],'license':'new geometry authored locally; texture sources CC0-1.0','method':'local Mixar/bpy scripted geometry; PBR texture maps, analytic metal','dimensions_m_z_up':[12,7,3.07],'scope':'Three empty roofless outdoor bays; cosmetic front drainage; artistic dimensions.'}
 for filename in ('test_geometry.py','test_joints.py'):
  result=subprocess.run([sys.executable,'-B',str(H/filename),str(S/'final-b.glb')],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  (S/(filename+'.log')).write_bytes(result.stdout);assert result.returncode==0,result.stdout.decode('utf8',errors='replace')
 (R/'output/bulk-material-storage-bays/repeatability.json').write_text(json.dumps({'identical':True,'sha256':hashes[1],'build_script_sha256':sha((H/'build.py').read_bytes()),'pipeline_sha256':sha(Path(__file__).read_bytes()),'files':['output/bulk-material-storage-bays/staging/final-a.glb','output/bulk-material-storage-bays/staging/final-b.glb']},indent=2)+'\n',encoding='utf8')
 (S/'final-b.asset.json').write_text(json.dumps(meta,indent=2)+'\n'); print('two identical fresh builds',hashes[0])
