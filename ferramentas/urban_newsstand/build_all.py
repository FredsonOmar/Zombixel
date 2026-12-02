"""Build twice in staging and audit actual bytes; publication is separate."""
import hashlib,importlib.util,json,os,struct,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];H=Path(__file__).resolve().parent;OUT=R/'output/urban-newsstand';S=OUT/'staging'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
shared=load('audit_shared',R/'ferramentas/neighborhood_garage_row/audit_export.py');valid=load('validator',R/'ferramentas/fuel_station/validate.py');tang=load('tangent',R/'ferramentas/structure_completion_batch/tangent_check.py')
def claim():
 c=json.loads((H/'ownership.json').read_text());assert (c['asset_id'],c['owner'],c['token'])==('urban_newsstand','fuel-market-continuous-urban-industrial','43e7fee8e5c546f3a22b56e87151756e')
def sha(b):return hashlib.sha256(b).hexdigest()
def correct(p):
 orig=p.read_bytes();a=valid.Audit(p);r=a.run();assert not r['errors'] and not r['warnings'],r
 before=tang.audit_tangent_basis(a)
 if before['passed']:return {'action':'none','before':before,'after':before}
 assert before['checked_corners']>0 and before['bad_corners']==before['checked_corners'] and before['uv_degenerate_triangles']==0 and not before['attribute_errors'] and before['min_tangent_alignment']>.98 and before['min_signed_bitangent_alignment']<0,before
 raw=bytearray(orig);base=28+struct.unpack_from('<I',raw,12)[0]
 for i in {p['attributes']['TANGENT'] for m in a.doc['meshes'] for p in m['primitives']}:
  ac=a.doc['accessors'][i];v=a.doc['bufferViews'][ac['bufferView']];assert ac['componentType']==5126 and ac['type']=='VEC4' and v['buffer']==0 and 'sparse' not in ac
  start=base+v.get('byteOffset',0)+ac.get('byteOffset',0);stride=v.get('byteStride',16)
  for n in range(ac['count']):
   off=start+n*stride+12;w=struct.unpack_from('<f',raw,off)[0];assert abs(w)==1;struct.pack_into('<f',raw,off,-w)
 p.write_bytes(raw);b=valid.Audit(p);res=b.run();after=tang.audit_tangent_basis(b);assert not res['errors'] and not res['warnings'] and after['passed'],(res,after)
 return {'action':'flip_proven_all_inverted_w','raw_sha256':sha(orig),'before':before,'after':after}
def main():
 claim();S.mkdir(parents=True,exist_ok=True);rows=[]
 for i in (1,2):
  p=S/('build%d.glb'%i);env=os.environ.copy();env['NEWSSTAND_STAGE']=str(p)
  proc=subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','-t','4','--python-exit-code','5','--python',str(H/'build.py')],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace');(S/('build%d.log'%i)).write_text(proc.stdout,encoding='utf8');assert proc.returncode==0,proc.stdout[-6000:]
  raw=p.read_bytes();(S/('build%d-raw.glb'%i)).write_bytes(raw);repair=correct(p);audit=shared.audit(p);assert audit['passed'],audit
  q=subprocess.run([sys.executable,'-B',str(H/'test_geometry.py'),str(p)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8',errors='replace');(S/('geometry%d.log'%i)).write_text(q.stdout,encoding='utf8');assert q.returncode==0,q.stdout
  rows.append({'sha256':sha(p.read_bytes()),'raw_sha256':sha(raw),'repair':repair,'audit':audit,'geometry':q.stdout})
 assert rows[0]['sha256']==rows[1]['sha256'] and rows[0]['raw_sha256']==rows[1]['raw_sha256'];claim();(OUT/'build-audit.json').write_text(json.dumps({'identical':True,'results':rows},indent=2)+'\n');print('BUILDS AUDITED',rows[0]['sha256'])
if __name__=='__main__':main()
