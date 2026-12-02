"""Correct only verified uniform W-sign mismatch in staged export, after independent derivative audit."""
import importlib.util, struct, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
v=load('v',ROOT/'ferramentas/hospital_corridors/validate.py'); t=load('t',ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
def main():
 p=ROOT/'output/rural-barn/candidate.glb'; a=v.Audit(p)
 class Adapter:
  doc=a.doc
  def accessor(self,i): return None,a.accessor(i)
 result=t.audit_tangent_basis(Adapter())
 assert result['triangles'] and result['bad_corners']==result['checked_corners'] and not result['uv_degenerate_triangles'] and not result['attribute_errors'] and result['min_tangent_alignment']>.98
 raw=bytearray(p.read_bytes()); json_size=struct.unpack_from('<I',raw,12)[0]; binstart=12+8+json_size+8
 ids={prim['attributes']['TANGENT'] for mesh in a.doc['meshes'] for prim in mesh['primitives']}
 for i in ids:
  ac=a.accessors[i]; view=a.views[ac['bufferView']]; assert ac['componentType']==5126 and ac['type']=='VEC4' and view['buffer']==0
  stride=view.get('byteStride',16); start=binstart+view.get('byteOffset',0)+ac.get('byteOffset',0)
  for j in range(ac['count']):
   off=start+j*stride+12; w=struct.unpack_from('<f',raw,off)[0]; assert abs(abs(w)-1)<1e-6; struct.pack_into('<f',raw,off,-w)
 original=p.read_bytes(); rejected=p.with_name('candidate-rejected-tangent-'+hashlib.sha256(original).hexdigest()+'.glb')
 if rejected.exists(): assert rejected.read_bytes()==original, 'rejected candidate hash collision'
 else: rejected.write_bytes(original)
 p.write_bytes(raw)
 print('corrected',hashlib.sha256(raw).hexdigest())
if __name__=='__main__': main()
