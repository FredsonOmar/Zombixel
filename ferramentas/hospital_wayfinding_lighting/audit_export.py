"""Independent audits plus guarded, proven handedness repair; import-safe."""
from pathlib import Path
import importlib.util, json, hashlib, struct
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/hospital-wayfinding-lighting'
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def audit(path,validator,tangent):
 a=validator.Audit(path);r=a.run();t=tangent.audit_tangent_basis(a);return r,t,a

def invert_tangents(path,a):
 raw=bytearray(path.read_bytes()); jsonlen=struct.unpack_from('<I',raw,12)[0]; binstart=12+8+jsonlen+8
 seen=set()
 for mesh in a.doc['meshes']:
  for prim in mesh['primitives']:
   idx=prim['attributes']['TANGENT']
   if idx in seen:continue
   seen.add(idx);ac=a.doc['accessors'][idx];view=a.doc['bufferViews'][ac['bufferView']]
   if ac['componentType']!=5126 or ac['type']!='VEC4' or 'sparse' in ac or view.get('buffer',0)!=0:raise ValueError('unsupported tangent representation')
   start=binstart+view.get('byteOffset',0)+ac.get('byteOffset',0);stride=view.get('byteStride',16)
   for i in range(ac['count']):
    off=start+i*stride+12;w=struct.unpack_from('<f',raw,off)[0]
    if abs(abs(w)-1)>1e-5:raise ValueError('unexpected W')
    struct.pack_into('<f',raw,off,-w)
 return raw

def main():
 validator=load('offline_validator',ROOT/'ferramentas/fuel_station/validate.py');tangent=load('independent_tangent',ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
 inventory=json.loads((OUT/'inventory.json').read_text(encoding='utf8')); reports=[];errors=[]
 for rec in inventory:
  path=ROOT/rec['path'];raw_hash=hashlib.sha256(path.read_bytes()).hexdigest();r,t,a=audit(path,validator,tangent);raw={'sha256':raw_hash,'audit':r,'tangent':t};repair='none'
  if not t['passed'] and t['bad_corners']==t['checked_corners'] and not t['uv_degenerate_triangles'] and not t['attribute_errors'] and t['min_tangent_alignment']>.98 and t['min_signed_bitangent_alignment']<0:
   candidate=OUT/'logs'/'candidate.glb';candidate.parent.mkdir(parents=True,exist_ok=True);candidate.write_bytes(invert_tangents(path,a));rr,tt,_=audit(candidate,validator,tangent)
   if rr['errors'] or not tt['passed']:raise ValueError('W inversion failed proof '+str(path))
   path.write_bytes(candidate.read_bytes());candidate.unlink();repair='W inverted only after raw audit proved every corner failed with aligned tangent, and candidate passed independent audit'
  r,t,a=audit(path,validator,tangent)
  if r['errors'] or not t['passed']: errors.append({'path':rec['path'],'audit':r,'tangent':t})
  rec.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),meshes=r['statistics']['meshes'],triangles=r['statistics']['triangles'])
  (path.with_suffix('.asset.json')).write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
  reports.append({'path':rec['path'],'raw':raw,'repair':repair,'final':{'audit':r,'tangent':t}})
 (OUT/'inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(OUT/'export-validation.json').write_text(json.dumps({'passed':not errors,'items':reports},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 if errors:raise RuntimeError('Audit failures: '+json.dumps(errors,ensure_ascii=False))
 print('AUDIT PASS',len(reports))
if __name__=='__main__':main()
