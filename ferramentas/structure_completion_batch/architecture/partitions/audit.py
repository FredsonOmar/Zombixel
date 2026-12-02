from pathlib import Path
import json, hashlib, sys, math
R=Path('C:/Projects/jogo godot 2'); sys.path.insert(0,str(R/'ferramentas/fuel_station')); from validate import Audit
A=R/'assets/environment_3d/structure_completion_batch/architecture/partitions'; O=R/'output/structure-completion-batch/architecture/partitions'
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def unit(a):
 l=math.sqrt(dot(a,a)); return tuple(x/l for x in a)
report=[]
for f in sorted(A.glob('*.glb')):
 a=Audit(f); result=a.run(); count=bad=degen=0
 for mesh in a.doc.get('meshes',[]):
  for p in mesh['primitives']:
   at=p['attributes']; pos=a.accessor(at['POSITION'])[1]; uv=a.accessor(at['TEXCOORD_0'])[1]; norms=a.accessor(at['NORMAL'])[1]; tang=a.accessor(at['TANGENT'])[1]; ix=[x[0] for x in a.accessor(p['indices'])[1]]
   for j in range(0,len(ix),3):
    q=ix[j:j+3]; e1=sub(pos[q[1]],pos[q[0]]); e2=sub(pos[q[2]],pos[q[0]]); d1=sub(uv[q[1]],uv[q[0]]); d2=sub(uv[q[2]],uv[q[0]]); det=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(det)<1e-12: degen+=1; continue
    t=unit(tuple((e1[k]*d2[1]-e2[k]*d1[1])/det for k in range(3))); b=unit(tuple((e2[k]*d1[0]-e1[k]*d2[0])/det for k in range(3)))
    for k in q:
     n=norms[k]; tv=tang[k]; count+=1
     if dot(t,tv[:3])<.99 or dot(cross(n,tv[:3]),b)*tv[3]<.99: bad+=1
 h=hashlib.sha256(f.read_bytes()).hexdigest(); second=O/(f.name.replace('__intact.glb','__second.glb')); h2=hashlib.sha256(second.read_bytes()).hexdigest()
 result.update({'sha256':h,'second_export_path':str(second.relative_to(R)),'second_sha256':h2,'deterministic':h==h2,'tangent_triangle_vertices_checked':count,'tangent_mismatches':bad,'degenerate_uv_triangles':degen}); report.append(result)
(O/'audit.json').write_text(json.dumps({'assets':report},indent=2),encoding='utf-8')
for x in report: print(Path(x['path']).name,x['status'],'deterministic',x['deterministic'],'tangent',x['tangent_mismatches'],'/',x['tangent_triangle_vertices_checked'],'UV degenerate',x['degenerate_uv_triangles'])
if any(x['errors'] or x['tangent_mismatches'] or x['degenerate_uv_triangles'] or not x['deterministic'] for x in report): sys.exit(1)
