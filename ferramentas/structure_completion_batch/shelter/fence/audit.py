import sys, json, math, importlib.util, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[4]; state=sys.argv[1]
spec=importlib.util.spec_from_file_location('prior_audit',R/'ferramentas/hospital_laboratory/audit.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
p=R/'assets/environment_3d/structure_completion_batch/shelter/fence'/('rural_timber_fence_'+state+'.glb'); a=m.Audit(p); a.run(); errors=a.errors; count=0; bad=0; deg=0
for mesh in a.doc['meshes']:
 for prim in mesh['primitives']:
  attrs=prim['attributes']; assert all(x in attrs for x in ('POSITION','NORMAL','TANGENT','TEXCOORD_0'))
  pos=np.array(a.accessor(attrs['POSITION'])[1]); uv=np.array(a.accessor(attrs['TEXCOORD_0'])[1]); n=np.array(a.accessor(attrs['NORMAL'])[1]); t=np.array(a.accessor(attrs['TANGENT'])[1]); idx=np.array(a.accessor(prim['indices'])[1]).flatten().reshape(-1,3)
  for ids in idx:
   p0,p1,p2=pos[ids]; u0,u1,u2=uv[ids]; e1=p1-p0; e2=p2-p0; d1=u1-u0; d2=u2-u0; det=d1[0]*d2[1]-d1[1]*d2[0]
   if abs(det)<1e-12: deg+=1; continue
   T=(e1*d2[1]-e2*d1[1])/det; B=(e2*d1[0]-e1*d2[0])/det
   for i in ids:
    nn=n[i]; tt=t[i,:3]; want=T-nn*np.dot(nn,T); L=np.linalg.norm(want)
    if L<1e-12 or abs(np.linalg.norm(nn)-1)>.02 or abs(np.linalg.norm(tt)-1)>.02 or abs(np.dot(nn,tt))>.02 or np.dot(want/L,tt)<.98 or np.dot(np.cross(nn,tt),B)*t[i,3]<=0: bad+=1
    count+=1
record=json.loads((R/'output/structure-completion-batch/shelter/fence'/(state+'_render.json')).read_text())
for image in record['images']:
 f=R/image['file']; assert hashlib.sha256(f.read_bytes()).hexdigest()==image['sha256']; im=Image.open(f); im.load()
assert record['glb_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
result={'state':state,'sha256':record['glb_sha256'],'container_audit':a.result,'tangent_uv':{'samples':count,'mismatches':bad,'uv_degenerate_triangles':deg},'support_check':'see reimported bounds and visual evidence; per-part contacts not yet measured','renders_decoded_hash_verified':True}
out=R/'output/structure-completion-batch/shelter/fence'/(state+'_audit.json'); out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(state,'errors',errors,'warnings',a.warnings,'tangent_bad',bad,'uv_degenerate',deg,'samples',count)
if errors or bad or deg: sys.exit(1)
