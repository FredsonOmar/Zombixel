from pathlib import Path
import sys,json,hashlib,math
from PIL import Image
R=Path('C:/Projects/jogo godot 2'); sys.path.insert(0,str(R/'ferramentas/fuel_station')); from validate import Audit
A=R/'assets/environment_3d/structure_completion_batch/architecture/surfaces'; O=R/'output/structure-completion-batch/architecture/surfaces'
def sub(a,b): return [x-y for x,y in zip(a,b)]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(v): return math.sqrt(dot(v,v))
assets=[]
for p in sorted(A.glob('*.glb')):
 a=Audit(p); result=a.run(); n=0; bad=0; uvdeg=0; min_t=1; min_b=1
 for mesh in a.doc['meshes']:
  for prim in mesh['primitives']:
   at=prim['attributes']; assert all(x in at for x in ('POSITION','NORMAL','TANGENT','TEXCOORD_0'))
   pos=a.accessor(at['POSITION'])[1]; uv=a.accessor(at['TEXCOORD_0'])[1]; tang=a.accessor(at['TANGENT'])[1]; ns=a.accessor(at['NORMAL'])[1]; inds=[x[0] for x in a.accessor(prim['indices'])[1]]
   for j in range(0,len(inds),3):
    i,k,l=inds[j:j+3]; e1=sub(pos[k],pos[i]); e2=sub(pos[l],pos[i]); d1=sub(uv[k],uv[i]); d2=sub(uv[l],uv[i]); det=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(det)<1e-12: uvdeg+=1; continue
    t=[(e1[x]*d2[1]-e2[x]*d1[1])/det for x in range(3)]; b=[(e2[x]*d1[0]-e1[x]*d2[0])/det for x in range(3)]
    for z in (i,k,l):
     normal=ns[z]; tv=tang[z][:3]; projected=[t[x]-normal[x]*dot(normal,t) for x in range(3)]; align=dot(projected,tv)/norm(projected); hand=dot(cross(normal,tv),b)*tang[z][3]/norm(b); min_t=min(min_t,align); min_b=min(min_b,hand); bad+=align<.99 or hand<.99; n+=1
 result['tangent_basis']={'triangle_corners_checked':n,'uv_degenerate_triangles':uvdeg,'bad_corners':bad,'minimum_tangent_alignment':min_t,'minimum_signed_bitangent_alignment':min_b}; result['sha256']=hashlib.sha256(p.read_bytes()).hexdigest(); assets.append(result)
 print(p.name,result['status'],result['tangent_basis'])
imgs=json.loads((O/'render-manifest.json').read_text()) if (O/'render-manifest.json').exists() else []
for im in imgs:
 with Image.open(R/im['path']) as x: x.load(); im['dimensions']=list(x.size)
report={'schema':1,'assets':assets,'renders':imgs,'sources':json.loads((A/'sources.json').read_text()),'deterministic_comparison':(O/'export1.sha256').read_text(),'visual_inspection':'Contact sheet inspected: all whole views framed and removed tile visible; detail views intentionally crop. Dirty state marks resemble pale raised streaks/debris rather than convincing dirt; aesthetic refinement pending.','notes':['Dimensions are artistic proposals, fit not verified.','Cracked state is surface markings over continuous solid floor.','No Godot, gameplay, visual approval or engine compatibility verification.']}
(O/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); assert len(assets)==6 and all(not x['errors'] and not x['tangent_basis']['bad_corners'] and not x['tangent_basis']['uv_degenerate_triangles'] for x in assets)
