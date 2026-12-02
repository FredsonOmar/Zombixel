"""Rebuild candidate, prove raw inversion, correct guarded tangent data, audit."""
from pathlib import Path
import hashlib,json,struct,subprocess,sys
R=Path(__file__).resolve().parents[2]
def main():
 owner=json.loads((R/'ferramentas/rural_wind_pump/ownership.json').read_text())
 if owner.get('owner')!='water-tower-footbridge-continuous-structures' or owner.get('asset_id')!='rural_wind_pump':raise RuntimeError('ownership mismatch')
 out=R/'output/rural-wind-pump';out.mkdir(parents=True,exist_ok=True);p=out/'candidate.glb'
 subprocess.run(['C:/Program Files/Mixar/mixar.exe','-b','--factory-startup','--threads','4','--python-exit-code','5','--python',str(R/'ferramentas/rural_wind_pump/build.py')],check=True)
 def audit(path):
  subprocess.run([sys.executable,str(R/'ferramentas/roadside_return_point/audit.py'),str(p),'--report',str(path)],check=True)
  return json.loads(path.read_text())
 report=audit(out/'audit-raw.json'); b=bytearray(p.read_bytes())
 if report['sha256']!=hashlib.sha256(b).hexdigest() or report['errors']:raise RuntimeError('raw audit invalid')
 n=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+n]);binary=20+n+8;seen=set()
 for it in report['primitives']:
  t=it['tangent_basis'];samples=t['vertex_triangle_samples']
  if not samples or t['handedness_mismatch_samples']!=samples or t['opposite_tangent_direction_samples'] or t['uv_degenerate_triangles'] or t['geometric_degenerate_triangles_skipped'] or t['normal_tangent_nonorthogonal_vertices_over_0_02']:raise RuntimeError('basis not uniformly inverted')
  idx=doc['meshes'][it['mesh']]['primitives'][it['primitive']]['attributes']['TANGENT']
  if idx in seen:continue
  seen.add(idx);a=doc['accessors'][idx];view=doc['bufferViews'][a['bufferView']]
  if a['componentType']!=5126 or a['type']!='VEC4' or view.get('buffer',0)!=0:raise RuntimeError('unsupported tangent layout')
  start=binary+view.get('byteOffset',0)+a.get('byteOffset',0);stride=view.get('byteStride',16)
  for i in range(a['count']):
   pos=start+i*stride+12;w=struct.unpack_from('<f',b,pos)[0]
   if abs(abs(w)-1)>1e-6:raise RuntimeError('bad tangent w')
   struct.pack_into('<f',b,pos,-w)
 p.write_bytes(b)
 meta=json.loads((out/'candidate.asset.json').read_text(encoding='utf8'));meta['sha256']=hashlib.sha256(b).hexdigest();meta['tangent_correction']='Per-accessor W reversed after uniform derivative evidence in audit-raw.json';(out/'candidate.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 result=audit(out/'audit.json')
 if result['status']!='PASS' or result['warnings'] or result['errors']:raise RuntimeError('final audit not clean')
 print('CANDIDATE',meta['sha256'])
if __name__=='__main__':main()
