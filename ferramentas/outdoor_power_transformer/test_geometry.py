"""Finite triangle-contact, exported closure, spacing and profile checks."""
from pathlib import Path
import hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'output/outdoor-power-transformer';TOL=1e-5
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('transformer_roof',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('transformer_audit',R/'ferramentas/roadside_return_point/audit.py')
def bounds(t):
 p=t.reshape(-1,3);return p.min(axis=0),p.max(axis=0)
def contact(a,b):
 la,ha=bounds(a);lb,hb=bounds(b);lo=np.maximum(la,lb);hi=np.minimum(ha,hb)
 if np.any(hi<lo-TOL):return 0
 hits=0
 for axis in range(3):
  other=[x for x in range(3) if x!=axis]
  if any(hi[x]-lo[x]<1e-6 for x in other):continue
  for f in (.25,.5,.75):
   for g in (.25,.5,.75):
    o=np.zeros(3);o[axis]=min(la[axis],lb[axis])-1;o[other[0]]=lo[other[0]]+(hi[other[0]]-lo[other[0]])*f;o[other[1]]=lo[other[1]]+(hi[other[1]]-lo[other[1]])*g;d=np.zeros(3);d[axis]=1
    aa=H.ray_hits(a,o,d);bb=H.ray_hits(b,o,d)
    if aa and bb and max(min(aa),min(bb))<=min(max(aa),max(bb))+TOL:hits+=1
 return hits
def main():
 model=O/'corrected.glb';a=A.RoadAudit(model);r=a.run();assert r['status']=='PASS' and not r['warnings'] and not r['errors'];p=H.transformed_parts(a)
 shells=[]
 for name,t in p.items():
  edges={};vol=0.
  for tri in t:
   vs=[tuple(np.round(v,6)) for v in tri];vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for i in range(3):
    v,w=vs[i],vs[(i+1)%3];edges.setdefault(tuple(sorted((v,w))),[]).append(1 if v<w else -1)
  assert all(len(v)==2 and sum(v)==0 for v in edges.values()),('shell',name);assert vol>1e-9,(name,vol);shells.append({'name':name,'volume':vol})
 pairs=[('Runner_0','Plinth'),('Runner_1','Plinth'),('Runner_0','Tank'),('Runner_1','Tank'),('Hatch','Tank')]
 for s in ('L','R'):
  for z in ('.76','1.69'):pass
  for z in ('0.76','1.69'):
   pairs.append(('Rail_%s_%s'%(s,z),'Tank'))
   for i in range(10):pairs.append(('Fin_%s_%02d'%(s,i),'Rail_%s_%s'%(s,z)))
 for i in range(3):pairs.extend([('Bushing_plate_%d'%i,'Tank'),('Bushing_%d'%i,'Bushing_plate_%d'%i)])
 for i in range(2):pairs.extend([('Reservoir_bracket_%d'%i,'Tank'),('Reservoir_bracket_%d'%i,'Reservoir')])
 checks=[]
 for x,y in pairs:
  n=contact(p[x],p[y]);assert n>0,(x,y);checks.append({'a':x,'b':y,'finite_ray_hits':n})
 assert not contact(p['Runner_0']+np.array([0,.05,0]),p['Plinth'])
 gaps=[]
 for s in ('L','R'):
  for i in range(9):
   lo,hi=bounds(p['Fin_%s_%02d'%(s,i)]);ll,hh=bounds(p['Fin_%s_%02d'%(s,i+1)]);gap=ll[0]-hi[0];assert gap>.01;gaps.append(float(gap))
 profiles=[]
 for i in range(3):
  t=p['Bushing_%d'%i];v=t.reshape(-1,3);center=np.array([(-.72,0,.72)[i],0]);rings=[]
  for h in sorted(set(np.round(v[:,1],5))):
   w=v[np.abs(v[:,1]-h)<1e-5];radii=np.sqrt((w[:,0]-center[0])**2+(w[:,2]-center[1])**2);rings.append((float(h),float(np.max(radii))))
  assert len(rings)>=12 and max(x[1] for x in rings)-min(x[1] for x in rings)>.05 and rings[-1][0]>2.5;profiles.append(rings)
 report={'status':'PASS','model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'closed_positive_shells':shells,'triangle_ray_contacts':checks,'lifted_support_rejected':True,'fin_gaps':gaps,'bushing_exported_radius_rings':profiles,'tolerance':TOL,'limitations':['Finite sampled contacts, not exhaustive; no electrical or structural certification, self-intersection or engine validation.']}
 (O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('PASS',len(shells),'shells',len(checks),'contacts')
if __name__=='__main__':main()
