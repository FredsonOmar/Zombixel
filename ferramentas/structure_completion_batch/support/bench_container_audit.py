from pathlib import Path
import sys,json,hashlib,math
from PIL import Image
R=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(R/'ferramentas/fuel_station')); from validate import Audit
A=R/'assets/environment_3d/structure_completion_batch/support'; O=R/'output/structure-completion-support-bench-container'
ids=['staff_bench_intact','hospital_supply_stack_stack_a','hospital_supply_stack_stack_b','hospital_supply_stack_stack_c','medical_loot_container_closed','medical_loot_container_open_empty']
def sub(a,b): return [x-y for x,y in zip(a,b)]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(v): return math.sqrt(dot(v,v))
reports=[]
for name in ids:
 p=A/(name+'.glb'); a=Audit(p); r=a.run(); n=bad=uvdeg=0; mt=mb=1
 for mesh in a.doc['meshes']:
  for prim in mesh['primitives']:
   at=prim['attributes']; assert all(x in at for x in ('POSITION','NORMAL','TANGENT','TEXCOORD_0'))
   pos=a.accessor(at['POSITION'])[1]; uv=a.accessor(at['TEXCOORD_0'])[1]; tang=a.accessor(at['TANGENT'])[1]; ns=a.accessor(at['NORMAL'])[1]; inds=[x[0] for x in a.accessor(prim['indices'])[1]]
   for j in range(0,len(inds),3):
    i,k,l=inds[j:j+3]; e1=sub(pos[k],pos[i]); e2=sub(pos[l],pos[i]); d1=sub(uv[k],uv[i]); d2=sub(uv[l],uv[i]); det=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(det)<1e-12: uvdeg+=1; continue
    t=[(e1[x]*d2[1]-e2[x]*d1[1])/det for x in range(3)]; b=[(e2[x]*d1[0]-e1[x]*d2[0])/det for x in range(3)]
    for z in (i,k,l):
     normal=ns[z]; tv=tang[z][:3]; projected=[t[x]-normal[x]*dot(normal,t) for x in range(3)]; length=norm(projected)
     if length<1e-12 or norm(b)<1e-12: bad+=1; continue
     align=dot(projected,tv)/length; hand=dot(cross(normal,tv),b)*tang[z][3]/norm(b); mt=min(mt,align); mb=min(mb,hand); bad+=align<.99 or hand<.99; n+=1
 img=O/(name+'.png')
 with Image.open(img) as im: im.load(); dims=im.size
 r['tangent_basis']={'triangle_corners_checked':n,'uv_degenerate_triangles':uvdeg,'bad_corners':bad,'minimum_tangent_alignment':mt,'minimum_signed_bitangent_alignment':mb}; r['sha256']=hashlib.sha256(p.read_bytes()).hexdigest(); r['render_sha256']=hashlib.sha256(img.read_bytes()).hexdigest(); r['render_dimensions']=dims; reports.append(r)
 print(name,r['status'],r['tangent_basis'],r['errors'])
(O/'audit.json').write_text(json.dumps(reports,indent=2),encoding='utf8')
if any(r['errors'] or r['tangent_basis']['bad_corners'] or r['tangent_basis']['uv_degenerate_triangles'] for r in reports): raise SystemExit(1)
