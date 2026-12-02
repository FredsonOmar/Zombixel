"""Triangle-based finite contact and winding checks on exported GLB."""
import sys,importlib.util,json,collections
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'ferramentas/neighborhood_garage_row'))
s=importlib.util.spec_from_file_location('contacts',R/'ferramentas/neighborhood_garage_row/test_roof_contacts.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
p=Path(sys.argv[1]);m=c.triangles(p)
vol={}
for name,f in m.items():
 edges=collections.Counter();v=0
 for a,b,d in f:
  v+=np.dot(a,np.cross(b,d))/6
  pts=[tuple(np.round(x,5)) for x in (a,b,d)]
  for q,r in zip(pts,pts[1:]+pts[:1]):edges[q,r]+=1
 assert all(n==1 and edges[r,q]==1 for (q,r),n in edges.items()),name
 vol[name]=v
print('signed volume',vol)
assert all(v>1e-8 for v in vol.values()), [(n,v) for n,v in vol.items() if v<=1e-8]
shell=m['Tank shell curved endcaps']; saddles=[v for n,v in m.items() if n.startswith('Saddle segment')]; plinths=[v for n,v in m.items() if n.startswith('Concrete plinth')]; assert len(saddles)==32 and len(plinths)==2
rows=[]
for saddle in saddles:
 x=(saddle[:,:,0].min()+saddle[:,:,0].max())/2; z=(saddle[:,:,2].min()+saddle[:,:,2].max())/2
 a=c.heights(saddle,x,z);b=c.heights(shell,x,z); assert a and b,(x,z)
 gap=min(b)-max(a);assert abs(gap)<1e-5,(x,z,gap);rows.append(gap)
for foot in plinths:
 assert abs(foot[:,:,1].min())<1e-6
 for x in (foot[:,:,0].min()+.1,foot[:,:,0].max()-.1):
  assert abs(max(c.heights(foot,x,0))-.38)<1e-6
# each cap and neck share contact/overlap in vertical axis and footprints; shell intersection checked on each neck center.
neck=[(n,f) for n,f in m.items() if n.startswith(('Hatch neck','Nozzle neck'))];assert len(neck)==3
for n,f in neck:
 x=(f[:,:,0].min()+f[:,:,0].max())/2;z=(f[:,:,2].min()+f[:,:,2].max())/2
 hits=c.heights(shell,x,z); assert hits and f[:,:,1].min()<max(hits)<f[:,:,1].max(),(n,hits)
for prefix1,prefix2 in [('Hatch neck','Hatch flange'),('Hatch flange','Hatch sealed lid'),('Nozzle neck','Nozzle closed flange')]:
 left=[v for n,v in m.items() if n.startswith(prefix1)];right=[v for n,v in m.items() if n.startswith(prefix2)];assert len(left)==len(right)
 for a in left:
  xa=(a[:,:,0].min()+a[:,:,0].max())/2;za=(a[:,:,2].min()+a[:,:,2].max())/2
  b=min(right,key=lambda t:abs((t[:,:,0].min()+t[:,:,0].max())/2-xa)+abs((t[:,:,2].min()+t[:,:,2].max())/2-za))
  gap=min(c.heights(b,xa,za))-max(c.heights(a,xa,za));assert abs(gap)<1e-5,(prefix1,prefix2,gap)
result={'model':str(p),'closed_positive_winding_solids':len(vol),'saddle_shell_samples':len(rows),'max_gap_m':max(abs(i) for i in rows),'neck_shell_samples':len(neck),'scope':'finite samples on exported triangles; not engineering or physics'}
print(json.dumps(result,indent=2));p.with_suffix('.geometry.json').write_text(json.dumps(result,indent=2)+'\n')
