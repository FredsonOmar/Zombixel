from pathlib import Path
import sys,json,hashlib,math
from PIL import Image
R=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(R/'ferramentas/fuel_station')); from validate import Audit
A=R/'assets/environment_3d/structure_completion_batch/support'; O=R/'output/structure-completion-batch/support'; O.mkdir(parents=True,exist_ok=True)
manifest=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text(encoding='utf8'))
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def sub(a,b): return [x-y for x,y in zip(a,b)]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a): return math.sqrt(dot(a,a))
items=[]
for item in manifest['items']:
 if item['group']!='support': continue
 for state in item['states']:
  name=item['id']+'_'+state; p=A/(name+'.glb'); entry={'id':item['id'],'state':state,'glb':str(p.resolve()),'sha256':h(p) if p.exists() else None,'meshes':0,'triangles':0,'renders':[],'validation':{}}
  if not p.exists(): entry['validation']['error']='missing'; items.append(entry); continue
  try:
   a=Audit(p); r=a.run(); entry['meshes']=r['statistics']['meshes']; entry['triangles']=r['statistics']['triangles']; n=bad=uvdeg=0; mt=mb=1.0
   for mesh in a.doc['meshes']:
    for prim in mesh['primitives']:
     at=prim['attributes']; pos=a.accessor(at['POSITION'])[1]; uv=a.accessor(at['TEXCOORD_0'])[1]; tang=a.accessor(at['TANGENT'])[1]; ns=a.accessor(at['NORMAL'])[1]; inds=[x[0] for x in a.accessor(prim['indices'])[1]]
     for j in range(0,len(inds),3):
      i,k,l=inds[j:j+3]; e1=sub(pos[k],pos[i]); e2=sub(pos[l],pos[i]); d1=sub(uv[k],uv[i]); d2=sub(uv[l],uv[i]); det=d1[0]*d2[1]-d1[1]*d2[0]
      if abs(det)<1e-12: uvdeg+=1; continue
      t=[(e1[x]*d2[1]-e2[x]*d1[1])/det for x in range(3)]; b=[(e2[x]*d1[0]-e1[x]*d2[0])/det for x in range(3)]
      for z in (i,k,l):
       normal=ns[z]; tv=tang[z][:3]; projected=[t[x]-normal[x]*dot(normal,t) for x in range(3)]; length=norm(projected)
       if length<1e-12 or norm(b)<1e-12: bad+=1; continue
       align=dot(projected,tv)/length; hand=dot(cross(normal,tv),b)*tang[z][3]/norm(b); mt=min(mt,align); mb=min(mb,hand); bad+=align<.99 or hand<.99; n+=1
   entry['validation']={'audit':r,'tangent_basis':{'triangle_corners_checked':n,'uv_degenerate_triangles':uvdeg,'bad_corners':bad,'minimum_tangent_alignment':mt,'minimum_signed_bitangent_alignment':mb},'supports_and_opening':'not independently tested','determinism':'not tested','visual_review':'pending independent review'}
  except Exception as ex: entry['validation']['exception']=repr(ex)
  for folder in ['output/structure-completion-batch/support','output/structure-completion-support-stretcher-bin','output/structure-completion-support-bench-container']:
   img=R/folder/(name+'.png')
   if img.exists():
    try:
     with Image.open(img) as im: im.load(); dims=list(im.size)
     entry['renders'].append({'path':str(img.resolve()),'sha256':h(img),'dimensions':dims})
    except Exception as ex: entry['validation']['render_decode_error']=repr(ex)
  items.append(entry)
result={'status':'incomplete','artifacts':items,'limitations':['PBR texture maps not reused','Determinism and support/opening geometry not independently tested','Visual review of every state and final board incomplete','Not imported in Godot or integrated']}
(O/'result.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
print('Wrote',O/'result.json')
for x in items:
 v=x['validation']; print(x['id'],x['state'],x['meshes'],x['triangles'],'renders',len(x['renders']),'bad',v.get('tangent_basis',{}).get('bad_corners'),'error',v.get('exception'))
