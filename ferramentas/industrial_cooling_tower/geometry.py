"""Finite world-triangle inspection; not engineering or collision certification."""
import hashlib, importlib.util, json, math, sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('pipe_geometry',ROOT/'ferramentas/industrial_pipe_rack/geometry.py'); g=importlib.util.module_from_spec(s); s.loader.exec_module(g)
def validate(meshes):
 errors=[]; measures={}
 def ck(ok,msg):
  if not ok: errors.append(msg)
 required=['SHELL','COLLECTION_FLOOR','LOW_BASE_RING']+['SUPPORT_%02d'%i for i in range(12)]
 if any(n not in meshes for n in required): return {'ok':False,'errors':['missing required component']}
 shell=meshes['SHELL']; floor=meshes['COLLECTION_FLOOR']; alltri=np.concatenate(list(meshes.values()))
 support=[]
 for i in range(12):
  post=meshes['SUPPORT_%02d'%i]; a=g.contact(shell,post,.015,5); b=g.contact(post,floor,.015,5); support.append({'shell':a,'floor':b}); ck(a['hits']>0 and b['hits']>0,'support contact %d'%i)
 measures['contacts']=support
 # Closed oriented welded shell: each edge must occur twice with opposite direction.
 edges={}
 for tri in shell:
  v=[tuple(np.rint(p/1e-5).astype(int)) for p in tri]
  for a,b in zip(v,v[1:]+v[:1]):
   key=tuple(sorted((a,b))); edges.setdefault(key,[]).append(1 if a<b else -1)
 bad=sum(len(v)!=2 or sum(v)!=0 for v in edges.values()); measures['bad_oriented_edges']=bad; ck(bad==0,'shell winding/closure')
 # Vertical cavity sampling against full assembly, excluding actual floor below 1m.
 cavity=[]
 for x in (-.8,-.4,0,.4,.8):
  for z in (-.8,-.4,0,.4,.8):
   h=g.hits(alltri,x,z); cavity.append(not any(1.0<y<9.21 for y in h))
 measures['cavity_samples']=sum(cavity); ck(all(cavity),'cavity obstructed')
 # Midpoint radial horizontal lines; first half of line from exterior to interior must have no hits.
 gaps=[]
 for i in range(12):
  a=2*math.pi*(i+.5)/12; c,s=math.cos(a),math.sin(a); t=alltri.copy(); x=t[:,:,0].copy(); z=t[:,:,2].copy(); t[:,:,0]=c*x+s*z; t[:,:,2]=-s*x+c*z
  h=g.hits(t,.8,0,axis=0); gaps.append(not any(0.1<x<3 for x in h))
 measures['open_gaps']=sum(gaps); ck(all(gaps),'blocked intake gap')
 # Horizontal lines through off-axis samples measure shell outer and inner chord radii.
 radii=[]
 for y in (1.55,4.,6.5,9.19):
  h=sorted(set(round(x,5) for x in g.hits(shell,y,.1,axis=0) if x>0)); radii.append(h)
 measures['section_positive_x']=radii
 ck(all(len(h)>=2 and .16<h[-1]-h[-2]<.21 for h in radii),'shell thickness')
 if all(len(h)>=2 for h in radii): ck(radii[0][-1]>radii[2][-1]+.35 and radii[3][-1]>radii[2][-1]+.04,'waist curvature')
 return {'ok':not errors,'errors':errors,'measures':measures}
if __name__=='__main__':
 path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'output/industrial-cooling-tower/candidate.glb'; meshes=g.load_triangles(path); result=validate(meshes); result['sha256']=hashlib.sha256(path.read_bytes()).hexdigest(); print(json.dumps(result,indent=2)); sys.exit(0 if result['ok'] else 1)
