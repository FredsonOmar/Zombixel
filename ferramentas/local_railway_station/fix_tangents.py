"""Correct only wholly inverted exported tangent handedness proven by audit.json."""
from pathlib import Path
import json, struct, hashlib
R=Path(__file__).resolve().parents[2]
def main():
 owner=json.loads((R/'ferramentas/local_railway_station/ownership.json').read_text())
 if owner['owner']!='water-tower-footbridge-continuous-structures': raise RuntimeError('ownership mismatch')
 p=R/'assets/environment_3d/local_railway_station/estacao_ferroviaria.glb'; report=json.loads((R/'output/local-railway-station/audit-raw.json').read_text())
 b=bytearray(p.read_bytes()); h=hashlib.sha256(b).hexdigest()
 if report['sha256']!=h or report['errors']: raise RuntimeError('audit does not match artifact')
 n=struct.unpack_from('<I',b,12)[0]; doc=json.loads(b[20:20+n]); binary=20+n+8; seen=set()
 for it in report['primitives']:
  t=it['tangent_basis']; samples=t['vertex_triangle_samples']
  if not samples or t['handedness_mismatch_samples']!=samples or t['opposite_tangent_direction_samples'] or t['uv_degenerate_triangles'] or t['geometric_degenerate_triangles_skipped']: raise RuntimeError('basis not uniformly inverted')
  prim=doc['meshes'][it['mesh']]['primitives'][it['primitive']]; idx=prim['attributes']['TANGENT']
  if idx in seen: continue
  seen.add(idx); a=doc['accessors'][idx]; view=doc['bufferViews'][a['bufferView']]
  if a['componentType']!=5126 or a['type']!='VEC4' or view.get('buffer',0)!=0: raise RuntimeError('unsupported layout')
  start=binary+view.get('byteOffset',0)+a.get('byteOffset',0); stride=view.get('byteStride',16)
  for i in range(a['count']):
   pos=start+i*stride+12; w=struct.unpack_from('<f',b,pos)[0]
   if abs(abs(w)-1)>1e-6: raise RuntimeError('bad handedness')
   struct.pack_into('<f',b,pos,-w)
 p.write_bytes(b)
 m=p.with_suffix('.asset.json'); meta=json.loads(m.read_text(encoding='utf8'));meta['sha256']=hashlib.sha256(b).hexdigest();meta['tangent_correction']='Per-accessor W reversal, only after UV-derivative audit proved every sampled tangent handedness inverted; ferramentas/local_railway_station/fix_tangents.py';m.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(meta['sha256'])
if __name__=='__main__': main()
