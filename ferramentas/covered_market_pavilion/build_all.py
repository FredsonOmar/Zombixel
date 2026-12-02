"""Two staged fresh builds, proof-gated tangent correction, tests, then publish."""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
import audit_export as api
R=api.ROOT; H=Path(__file__).resolve().parent; OUT=R/'output/covered-market-pavilion'; MODEL=api.MODEL
validator=api.shared.load('market_validate',R/'ferramentas/fuel_station/validate.py'); tang=api.shared.load('market_tangent',R/'ferramentas/structure_completion_batch/tangent_check.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def claim():
 c=json.loads((H/'ownership.json').read_text());assert c['token']=='df2f164c14a94e6f9e8c65ccaac36b71' and c['asset_id']=='covered_market_pavilion' and c['owner']=='fuel-reception-garages-bandstand-market-sequence'
def correct(path):
 original=path.read_bytes();a=validator.Audit(path);r=a.run()
 if r['errors'] or r['warnings']:raise RuntimeError(r)
 before=tang.audit_tangent_basis(a)
 if before['passed']:return {'action':'none','before':before,'after':before}
 if not (before['checked_corners']>0 and before['bad_corners']==before['checked_corners'] and before['uv_degenerate_triangles']==0 and not before['attribute_errors'] and before['min_tangent_alignment']>.98 and before['min_signed_bitangent_alignment']<0):raise RuntimeError(('unexpected tangent defect',before))
 raw=bytearray(original);jlen=struct.unpack_from('<I',raw,12)[0];base=28+jlen
 ids={p['attributes']['TANGENT'] for m in a.doc['meshes'] for p in m['primitives']}
 for i in ids:
  ac=a.doc['accessors'][i];v=a.doc['bufferViews'][ac['bufferView']]
  if ac['componentType']!=5126 or ac['type']!='VEC4' or v['buffer']!=0 or 'sparse' in ac:raise RuntimeError('unsupported tangent accessor')
  start=base+v.get('byteOffset',0)+ac.get('byteOffset',0);stride=v.get('byteStride',16)
  for n in range(ac['count']):
   off=start+n*stride+12;w=struct.unpack_from('<f',raw,off)[0]
   if abs(w)!=1:raise RuntimeError('bad W')
   struct.pack_into('<f',raw,off,-w)
 candidate=path.with_name(path.stem+'-corrected.glb');candidate.write_bytes(raw)
 b=validator.Audit(candidate);res=b.run();after=tang.audit_tangent_basis(b)
 if res['errors'] or res['warnings'] or not after['passed']:raise RuntimeError((res,after))
 os.replace(candidate,path)
 return {'action':'flip_proven_all_inverted_w','raw_sha256':sha(original),'before':before,'after':after}
def main():
 claim();OUT.mkdir(parents=True,exist_ok=True);stage=OUT/'staging';stage.mkdir(exist_ok=True);exe=Path(os.environ.get('MIXAR_EXE','C:/Program Files/Mixar/mixar.exe'))
 results=[]
 for i in (1,2):
  path=stage/('build%d.glb'%i);env=os.environ.copy();env['PAVILION_STAGE']=str(path);env['TMPDIR']='C:/Users/Freds/AppData/Local/hermes/cache/scratch'
  p=subprocess.run([str(exe),'-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(H/'build.py')],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
  (stage/('build%d.log'%i)).write_text(p.stdout,encoding='utf8')
  if p.returncode:raise RuntimeError(p.stdout[-6000:])
  raw=path.read_bytes();(stage/('build%d-raw.glb'%i)).write_bytes(raw)
  repair=correct(path);digest=sha(path.read_bytes());again=correct(path)
  if again['action']!='none' or digest!=sha(path.read_bytes()):raise RuntimeError('not idempotent')
  report=api.audit(path)
  if not report['passed']:raise RuntimeError(report)
  t=subprocess.run([sys.executable,'-B',str(H/'test_geometry.py'),str(path)],cwd=str(R),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace')
  (stage/('geometry%d.log'%i)).write_text(t.stdout,encoding='utf8')
  if t.returncode:raise RuntimeError(t.stdout)
  results.append({'build':i,'sha256':digest,'raw_sha256':sha(raw),'repair':repair,'test_output':t.stdout,'audit':report})
 if results[0]['sha256']!=results[1]['sha256'] or results[0]['raw_sha256']!=results[1]['raw_sha256']:raise RuntimeError('build bytes differ')
 claim();MODEL.parent.mkdir(parents=True,exist_ok=True)
 metadata=json.loads((stage/'build2.asset.json').read_text());metadata['sha256']=results[1]['sha256'];metadata['tangent_correction']=results[1]['repair']['action'];metadata['raw_sha256']=results[1]['raw_sha256']
 # Audited candidate was already tested; replace individual files atomically.
 temp=MODEL.with_suffix('.glb.candidate');temp.write_bytes((stage/'build2.glb').read_bytes());os.replace(temp,MODEL)
 mt=MODEL.with_suffix('.asset.json.candidate');mt.write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(mt,MODEL.with_suffix('.asset.json'))
 report={'identical':True,'results':results,'rendered':False,'engine_tested':False};(OUT/'build-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('SUCCESS',json.dumps({'sha256':results[1]['sha256'],'raw_sha256':results[1]['raw_sha256'],'meshes':metadata['meshes'],'triangles':metadata['triangles']}))
if __name__=='__main__':main()
