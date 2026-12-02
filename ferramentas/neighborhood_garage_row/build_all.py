"""Build twice and correct only proven fully-inverted exporter handedness."""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
from audit_export import ROOT, MODEL, load
validator=load('validation',ROOT/'ferramentas/fuel_station/validate.py')
tangents=load('basis',ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
OUT=ROOT/'output/neighborhood-garage-row'; OUT.mkdir(parents=True,exist_ok=True)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def correct():
 a=validator.Audit(MODEL); resource=a.run(); assert not resource['errors'] and not resource['warnings'],resource
 t=tangents.audit_tangent_basis(a)
 if t['passed']:
  return {'repair':'none','before':t,'after':t}
 assert t['checked_corners']>0 and t['bad_corners']==t['checked_corners'] and t['uv_degenerate_triangles']==0 and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0, t
 original=MODEL.read_bytes(); raw=bytearray(original)
 controls=OUT/'raw-controls';controls.mkdir(exist_ok=True)
 control=controls/(hashlib.sha256(original).hexdigest()+'.glb')
 if not control.exists():
  with control.open('xb') as f: f.write(original)
 assert control.read_bytes()==original
 jlen=struct.unpack_from('<I',raw,12)[0]; binary_start=12+8+jlen+8; ids=set()
 for mesh in a.doc['meshes']:
  for primitive in mesh['primitives']: ids.add(primitive['attributes']['TANGENT'])
 for i in ids:
  ac=a.doc['accessors'][i]; v=a.doc['bufferViews'][ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4' and v['buffer']==0 and 'sparse' not in ac
  start=binary_start+v.get('byteOffset',0)+ac.get('byteOffset',0); stride=v.get('byteStride',16)
  for n in range(ac['count']):
   off=start+n*stride+12; w=struct.unpack_from('<f',raw,off)[0]; assert abs(w)==1; struct.pack_into('<f',raw,off,-w)
 candidate=OUT/'tangent-candidate.glb';candidate.write_bytes(raw)
 b=validator.Audit(candidate);resource=b.run();assert not resource['errors'] and not resource['warnings'],resource
 after=tangents.audit_tangent_basis(b);assert after['passed'],after
 os.replace(candidate,MODEL)
 meta=MODEL.with_suffix('.asset.json'); data=json.loads(meta.read_text(encoding='utf8')); data['sha256']=digest(MODEL); data['tangent_correction']='W invertido apos verificar todas as bases derivadas; build_all.py'; meta.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 return {'repair':'flipped_proven_inverted_W','raw_control':control.relative_to(ROOT).as_posix(),'raw_sha256':hashlib.sha256(original).hexdigest(),'before':t,'after':after}
results=[]
for i in range(2):
 cmd=['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(ROOT/'ferramentas/neighborhood_garage_row/build.py')]
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace'); (OUT/f'build-{i+1}.log').write_text(p.stdout,encoding='utf8'); assert p.returncode==0,p.stdout[-4000:]
 correction=correct(); results.append({'build':i+1,'sha256':digest(MODEL),'tangent':correction})
assert results[0]['sha256']==results[1]['sha256'],results
final=load('garage_final_audit',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py').audit(MODEL);assert final['passed'],final
(OUT/'audit.json').write_text(json.dumps(final,indent=2)+'\n',encoding='utf8')
(OUT/'determinism.json').write_text(json.dumps({'identical':True,'results':results},indent=2)+'\n',encoding='utf8'); print(json.dumps(results,indent=2))
