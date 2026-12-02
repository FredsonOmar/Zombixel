"""Validate transformed exported triangles, contacts and actual board primitives."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();raw=a.model.read_bytes();digest=hashlib.sha256(raw).hexdigest()
 try:
  audit=load(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);r=audit.run();assert not r['errors'] and not r['warnings']
  helper=load(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(audit);ray=helper.ray_hits
  expected={'table base','table pedestal','table slab'}|{'frame '+s for s in ['north','south','east','west']}|{f'cell {i} {j}' for i in range(8) for j in range(8)}|{f'stool {s} {t}' for s in ['north','south','east','west'] for t in ['base','pedestal','seat']}
  assert set(parts)==expected,(set(parts)^expected)
  bounds={};volumes={}
  for n,t in parts.items():
   edges={};orient={};v=0
   for tri in t:
    v+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;verts=[tuple(np.round(x,6)) for x in tri]
    for i in range(3):
     x,y=verts[i],verts[(i+1)%3];e=tuple(sorted((x,y)));edges[e]=edges.get(e,0)+1;orient[e]=orient.get(e,0)+(1 if x<y else -1)
   assert v>1e-10 and all(k==2 for k in edges.values()) and all(k==0 for k in orient.values()),n
   pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
   assert len(pts)==8 and all(len(np.unique(pts[:,i]))==2 for i in range(3)) and np.all(np.max(np.abs(norm),axis=1)>.99999),n
   bounds[n]=(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0));volumes[n]=v
  names=sorted(parts);overlaps=[]
  for i,n in enumerate(names):
   for m in names[i+1:]:
    if np.all(np.minimum(bounds[n][1],bounds[m][1])-np.maximum(bounds[n][0],bounds[m][0])>1e-5):overlaps.append([n,m])
  assert not overlaps,overlaps
  doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);nodes={n['name']:n for n in doc['nodes'] if 'mesh' in n}
  cells={}
  for i in range(8):
   for j in range(8):
    n=f'cell {i} {j}';lo,hi=bounds[n];center=(lo+hi)/2
    assert np.allclose(center,[-.385+i*.11,.725,.385-j*.11],atol=1e-5),(n,center)
    assert np.allclose(hi-lo,[.11,.01,.11],atol=1e-5),n
    primitive=doc['meshes'][nodes[n]['mesh']]['primitives'];assert len(primitive)==1
    cells[(i,j)]=doc['materials'][primitive[0]['material']]['name']
  def valid(c):return len(c)==64 and all(c.get((i,j))==('board light mineral' if (i+j)%2==0 else 'board dark mineral') for i in range(8) for j in range(8))
  assert valid(cells);changed=cells.copy();changed[(0,0)]='board dark mineral';assert not valid(changed);changed=cells.copy();del changed[(0,0)];assert not valid(changed)
  graph=[('table pedestal','table base'),('table slab','table pedestal')]+[('frame '+s,'table slab') for s in ['north','south','east','west']]+[(f'cell {i} {j}','table slab') for i in range(8) for j in range(8)]
  for s in ['north','south','east','west']:graph += [(f'stool {s} pedestal',f'stool {s} base'),(f'stool {s} seat',f'stool {s} pedestal')]
  def contact(u,l,removed=False,shift=0):
   lo=np.maximum(bounds[u][0],bounds[l][0]);hi=np.minimum(bounds[u][1],bounds[l][1]);U=parts[u].copy();U[:,:,1]+=shift;L=np.empty((0,3,3)) if removed else parts[l]
   if hi[0]-lo[0]<1e-6 or hi[2]-lo[2]<1e-6:return False
   for f in [.3,.7]:
    for g in [.3,.7]:
     o=np.array([lo[0]+(hi[0]-lo[0])*f,-1.,lo[2]+(hi[2]-lo[2])*g]);d=np.array([0.,1.,0.]);uu=ray(U,o,d);ll=ray(L,o,d)
     if not uu or not ll or abs(min(uu)-max(ll))>1e-5:return False
   return True
  for u,l in graph:assert contact(u,l) and not contact(u,l,True) and not contact(u,l,shift=.03),(u,l)
  for n in ['table base']+[f'stool {s} base' for s in ['north','south','east','west']]:
   lo,hi=bounds[n];assert abs(lo[1])<1e-6
   for x in [.25,.75]:
    for z in [.25,.75]:
     o=np.array([lo[0]+(hi[0]-lo[0])*x,-.1,lo[2]+(hi[2]-lo[2])*z]);hits=ray(parts[n],o,np.array([0.,1.,0.]));assert hits and abs(min(hits)-.1)<1e-6
  alltri=np.concatenate(list(parts.values()));clear=[]
  def blocked(t,o,d,length):return any(x<length-1e-6 for x in ray(t,o,d))
  # Four radial passages between table edge and seats, at heights below and above seat.
  for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)]:
   for h in [.12,.35,.52]:
    o=np.array([dx*.535,h,dz*.535]);d=np.array([dx,0.,dz]);length=.12
    assert not blocked(alltri,o,d,length),(o,d)
    fake=parts['table slab'].copy();fake[:,:,1]-=.5;fake[:,:,0]+=dx*.6;fake[:,:,2]+=dz*.6
    # blocker from an existing actual box, centered directly on ray
    fake=parts['table base'].copy();fake=(fake-np.array([0.,.04,0.]))*.08+np.array([dx*.59,h,dz*.59])
    assert blocked(np.concatenate([alltri,fake]),o,d,length);clear.append(o.tolist())
  # Four tangential under-table corridors, sampled along each side of the pedestal.
  under=[]
  for z in [-.38,.38]:
   for h in [.12,.35,.55]:
    o=np.array([-.49,h,z]);d=np.array([1.,0.,0.]);length=.98
    assert not blocked(alltri,o,d,length),(o,d)
    fake=parts['table base'].copy();fake=(fake-np.array([0.,.04,0.]))*.08+np.array([0.,h,z])
    assert blocked(np.concatenate([alltri,fake]),o,d,length);under.append(o.tolist())
  out={'passed':True,'sha256':digest,'inventory':names,'physical_board_cells':len(cells),'support_graph':graph,'shell_signed_volumes':volumes,'exact_box_positive_overlaps':overlaps,'clearance_samples':clear,'under_table_corridors':under,'controls':'per-support missing and raised, swapped color, missing cell, clearance synthetic blockers','limitations':'Finite transformed-triangle ray samples; not physics, ergonomics or aesthetic approval.'}
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n');raise
 a.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
