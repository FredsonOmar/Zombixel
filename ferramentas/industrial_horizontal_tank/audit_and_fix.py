"""Audit staged raw export and correct only uniformly reversed tangent W."""
import hashlib, importlib.util, json, struct, sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
valid=load('culvert_validator',R/'ferramentas/fuel_station/validate.py')
tang=load('culvert_tangent',R/'ferramentas/structure_completion_batch/tangent_check.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 c=json.loads((R/'ferramentas/industrial_horizontal_tank/ownership.json').read_text());assert (c['asset_id'],c['owner'],c['token'],c['status'])==('industrial_horizontal_tank','fuel-market-continuous-urban-industrial','c60a6aab7fa4462094a1fe02563723e5','reserved')
 p=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();root=(R/'output/industrial-horizontal-tank').resolve();assert p.is_relative_to(root) and out.is_relative_to(root) and p!=out
 raw=p.read_bytes();a=valid.Audit(p);res=a.run();before=tang.audit_tangent_basis(a);assert not res['errors'] and not res['warnings']
 assert before['checked_corners'] and before['bad_corners']==before['checked_corners'] and before['uv_degenerate_triangles']==0 and not before['attribute_errors'] and before['min_tangent_alignment']>.98 and before['min_signed_bitangent_alignment']<0,before
 b=bytearray(raw);base=28+struct.unpack_from('<I',b,12)[0]
 for i in {q['attributes']['TANGENT'] for m in a.doc['meshes'] for q in m['primitives']}:
  ac=a.doc['accessors'][i];v=a.doc['bufferViews'][ac['bufferView']];assert ac['componentType']==5126 and ac['type']=='VEC4' and v['buffer']==0 and 'sparse' not in ac
  start=base+v.get('byteOffset',0)+ac.get('byteOffset',0);stride=v.get('byteStride',16)
  for n in range(ac['count']):
   off=start+n*stride+12;w=struct.unpack_from('<f',b,off)[0];assert abs(w)==1;struct.pack_into('<f',b,off,-w)
 out.write_bytes(b);check=valid.Audit(out);r=check.run();after=tang.audit_tangent_basis(check);assert not r['errors'] and not r['warnings'] and after['passed'],(r,after)
 report={'raw_sha256':sha(raw),'fixed_sha256':sha(b),'raw_audit':res,'raw_tangent':before,'fixed_audit':r,'fixed_tangent':after,'action':'flip tangent W only after uniform inversion proven; staging only'}
 out.with_suffix('.audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
