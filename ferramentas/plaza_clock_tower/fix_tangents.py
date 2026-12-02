"""Staging-only W correction, guarded by the complete matching raw audit."""
from pathlib import Path
import json, struct, hashlib
R=Path(__file__).resolve().parents[2]
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
 owner=json.loads((R/'ferramentas/plaza_clock_tower/ownership.json').read_text())
 if owner['owner']!='water-tower-footbridge-continuous-structures' or owner['asset_id']!='plaza_clock_tower': raise RuntimeError('ownership mismatch')
 p=R/'output/plaza-clock-tower/candidate.glb'; report=json.loads((R/'output/plaza-clock-tower/raw-audit.json').read_text()); b=bytearray(p.read_bytes())
 if report['sha256']!=sha(b) or report['errors']: raise RuntimeError('audit does not match artifact')
 n=struct.unpack_from('<I',b,12)[0]; doc=json.loads(b[20:20+n]); binary=20+n+8; seen=set()
 if len(report['primitives']) != sum(len(m['primitives']) for m in doc['meshes']): raise RuntimeError('incomplete audit')
 for it in report['primitives']:
  t=it['tangent_basis']; samples=t['vertex_triangle_samples']
  if not samples or t['handedness_mismatch_samples']!=samples or any(t[k] for k in ('opposite_tangent_direction_samples','uv_degenerate_triangles','geometric_degenerate_triangles_skipped','normal_tangent_nonorthogonal_vertices_over_0_02')): raise RuntimeError('basis not uniformly inverted')
  idx=doc['meshes'][it['mesh']]['primitives'][it['primitive']]['attributes']['TANGENT']
  if idx in seen: continue
  seen.add(idx); a=doc['accessors'][idx]; view=doc['bufferViews'][a['bufferView']]
  if a['componentType']!=5126 or a['type']!='VEC4' or view.get('buffer',0)!=0: raise RuntimeError('unsupported layout')
  start=binary+view.get('byteOffset',0)+a.get('byteOffset',0); stride=view.get('byteStride',16)
  for i in range(a['count']):
   pos=start+i*stride+12; w=struct.unpack_from('<f',b,pos)[0]
   if abs(abs(w)-1)>1e-6: raise RuntimeError('bad handedness')
   struct.pack_into('<f',b,pos,-w)
 out=p.with_name('corrected.glb'); out.write_bytes(b)
 meta=json.loads(p.with_suffix('.asset.json').read_text(encoding='utf8'));meta['file']=out.name;meta['raw_sha256']=report['sha256'];meta['sha256']=sha(b);meta['tangent_correction']='Measured uniform W reversal; raw audit bound by SHA256; per-accessor guarded correction';out.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(meta['sha256'])
if __name__=='__main__': main()
