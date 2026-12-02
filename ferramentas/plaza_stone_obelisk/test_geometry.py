"""Contact, taper and closed shells tested on actual GLB transformed triangles."""
from pathlib import Path
import hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'output/plaza-stone-obelisk';TOL=1e-5
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('obelisk_roof_helpers',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('obelisk_audit',R/'ferramentas/roadside_return_point/audit.py')
def bounds(t):
 p=t.reshape(-1,3);return p.min(axis=0),p.max(axis=0)
def contact(a,b,label):
 lo,hi=bounds(a);ul,uh=bounds(b);assert abs(hi[1]-ul[1])<TOL,(label,hi,ul)
 # Sample center and four distributed points within upper footprint.
 half=min(uh[0]-ul[0],uh[2]-ul[2])*.2
 rows=[]
 for x,z in [(0,0),(-half,-half),(half,-half),(-half,half),(half,half)]:
  origin=np.array([x,hi[1]+.002,z]);direction=np.array([0.,-1.,0.]);aa=H.ray_hits(a,origin,direction);bb=H.ray_hits(b,origin,direction);assert aa and bb,(label,x,z);gap=abs(min(aa)-min(bb));assert gap<TOL,(label,gap);rows.append({'joint':label,'x':x,'z':z,'gap':gap})
 return rows
def main():
 model=O/'corrected.glb';audit=A.RoadAudit(model);r=audit.run();assert r['status']=='PASS' and not r['warnings'] and not r['errors'];parts=H.transformed_parts(audit)
 names=['Base','Step','Pedestal','Cap','Shaft','Tip'];assert set(parts)==set(names),list(parts)
 rows=[]
 for a,b in zip(names,names[1:]):rows+=contact(parts[a],parts[b],a+'/'+b)
 shells=[]
 for name,t in parts.items():
  edges={};vol=0.
  for tri in t:
   vs=[tuple(np.round(v,7)) for v in tri];vol+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
   for i in range(3):
    a,b=vs[i],vs[(i+1)%3];edges.setdefault(tuple(sorted((a,b))),[]).append(1 if a<b else -1)
  assert all(len(v)==2 and sum(v)==0 for v in edges.values()),('unclosed or wrong winding',name);assert vol>1e-8,(name,vol);shells.append({'name':name,'volume':vol,'edges':len(edges)})
 shaft=parts['Shaft'].reshape(-1,3);levels=[]
 for y in [shaft[:,1].min(),shaft[:,1].max()]:
  ring=shaft[np.abs(shaft[:,1]-y)<TOL];x=ring[:,0];z=ring[:,2];levels.append({'height':float(y),'min_x':float(x.min()),'max_x':float(x.max()),'min_z':float(z.min()),'max_z':float(z.max()),'width_x':float(x.max()-x.min()),'width_z':float(z.max()-z.min())})
 assert levels[0]['width_x']>levels[1]['width_x']>0
 tip=parts['Tip'].reshape(-1,3);top=tip[np.abs(tip[:,1]-tip[:,1].max())<TOL];assert len(top)>=4 and np.max(np.abs(top[:,[0,2]]))<TOL
 try:contact(parts['Cap'],parts['Shaft']+np.array([0,.02,0]),'lift control')
 except AssertionError:pass
 else:raise AssertionError('lift control accepted')
 result={'status':'PASS','model_sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'tolerance':TOL,'contact_samples':rows,'closed_shells':shells,'shaft_low_high_rings':levels,'tip_apex':[float(x) for x in top[0]],'lift_control_rejected':True,'limitations':['Finite contact samples; not exhaustive self-intersection or structural verification.','No engine, collision, gameplay or human approval.']}
 (O/'geometry-check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('PASS',len(shells),'closed shells',len(rows),'contact samples',levels)
if __name__=='__main__':main()
