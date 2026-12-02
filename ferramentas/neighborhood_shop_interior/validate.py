"""Strict asset-specific checks layered on the read-only corridor GLB auditor."""
from pathlib import Path
import importlib.util, json, math, hashlib, sys
ROOT=Path(__file__).resolve().parents[2]; PATH=ROOT/'assets/environment_3d/neighborhood_shop_interior/neighborhood_shop_interior.glb'; REPORT=ROOT/'output/neighborhood-shop-interior/validation.json'
spec=importlib.util.spec_from_file_location('corridor_audit', ROOT/'ferramentas/hospital_corridors/validate.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
def sub(a,b): return [x-y for x,y in zip(a,b)]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def main():
 audit=module.Audit(PATH); result=audit.run(); errors=result['errors']; tests=0
 for mesh in audit.doc['meshes']:
  for p in mesh['primitives']:
   at=p['attributes']
   if any(n not in at for n in ('NORMAL','TANGENT','TEXCOORD_0')): errors.append('required NORMAL/TANGENT/TEXCOORD_0 missing'); continue
   pos=audit.accessor(at['POSITION']); uv=audit.accessor(at['TEXCOORD_0']); normal=audit.accessor(at['NORMAL']); tangent=audit.accessor(at['TANGENT']); ids=[x[0] for x in audit.accessor(p['indices'])]
   for j in range(0,len(ids),3):
    a,b,c=ids[j:j+3]; e1=sub(pos[b],pos[a]); e2=sub(pos[c],pos[a]); d1=sub(uv[b],uv[a]); d2=sub(uv[c],uv[a]); det=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(det)<1e-12: errors.append('degenerate UV triangle'); continue
    geom=cross(e1,e2); T=[(e1[i]*d2[1]-e2[i]*d1[1])/det for i in range(3)]; B=[(-e1[i]*d2[0]+e2[i]*d1[0])/det for i in range(3)]
    for k in (a,b,c):
     n=normal[k]; t=tangent[k]; tests+=1
     if dot(geom,n)<=0 or dot(T,t[:3])<=0 or dot(cross(n,t[:3]),B)*t[3]<=0: errors.append('triangle winding / tangent UV basis mismatch'); break
 if audit.metrics['degenerate_triangles']: errors.append('degenerate geometric triangles')
 if not audit.metrics['images'] or not all(x['decoded'] for x in audit.metrics['images']): errors.append('missing or undecoded embedded image')
 result['strict_basis_vertices_checked']=tests; result['sha256']=hashlib.sha256(PATH.read_bytes()).hexdigest(); result['status']='invalid' if errors else 'pass'; result['limitations']=['Base auditor does not verify node transforms, material appearance, UV overlap or engine import.']; REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8'); print(json.dumps(result,indent=2)); return int(bool(errors))
if __name__=='__main__': sys.exit(main())
