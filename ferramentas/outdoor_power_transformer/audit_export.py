"""Hash-bound, measured tangent handedness correction for this staging model."""
from pathlib import Path
import json,struct,hashlib,importlib.util
R=Path(__file__).resolve().parents[2];O=R/'output/outdoor-power-transformer'
spec=importlib.util.spec_from_file_location('transformer_build',R/'ferramentas/outdoor_power_transformer/build.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
def sha(b):return hashlib.sha256(b).hexdigest()
def correct_bytes(raw,report):
 b=bytearray(raw)
 if report['sha256']!=sha(b) or report['errors']:raise ValueError('unmatched raw audit')
 if report['status']=='PASS' and not report['warnings']:
  return bytes(b),'already_correct'
 n=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+n]);base=28+n;seen=set()
 if len(report['primitives'])!=sum(len(m['primitives']) for m in doc['meshes']):raise ValueError('incomplete audit')
 for it in report['primitives']:
  t=it['tangent_basis'];samples=t['vertex_triangle_samples']
  if not samples or t['handedness_mismatch_samples']!=samples or any(t[k] for k in ('opposite_tangent_direction_samples','uv_degenerate_triangles','geometric_degenerate_triangles_skipped','normal_tangent_nonorthogonal_vertices_over_0_02')):raise ValueError('mixed/invalid basis')
  idx=doc['meshes'][it['mesh']]['primitives'][it['primitive']]['attributes']['TANGENT']
  if idx in seen:continue
  seen.add(idx);a=doc['accessors'][idx];v=doc['bufferViews'][a['bufferView']]
  if a['componentType']!=5126 or a['type']!='VEC4' or v.get('buffer',0)!=0:raise ValueError('unsupported')
  start=base+v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',16)
  for i in range(a['count']):
   at=start+i*stride+12;w=struct.unpack_from('<f',b,at)[0]
   if abs(abs(w)-1)>1e-6:raise ValueError('bad w')
   struct.pack_into('<f',b,at,-w)
 return bytes(b),'corrected'
def main():
 build.claim();raw=(O/'raw.glb').read_bytes();report=json.loads((O/'raw-audit.json').read_text())
 corrected,status=correct_bytes(raw,report)
 (O/'corrected.glb').write_bytes(corrected);print(status,sha(corrected))
if __name__=='__main__':main()
