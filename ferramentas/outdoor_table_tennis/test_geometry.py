"""Finite transformed-triangle support, shell, exact-box and clearance checks."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np
R=Path(__file__).resolve().parents[2]
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();digest=hashlib.sha256(a.model.read_bytes()).hexdigest()
 try:
  audit=load(R/'ferramentas/roadside_return_point/audit.py').RoadAudit(a.model);r=audit.run();assert not r['errors'] and not r['warnings']
  helper=load(R/'ferramentas/plaza_clock_tower/roof_check.py');parts=helper.transformed_parts(audit);ray=helper.ray_hits
  expected={'mineral tabletop','net post near','net post far','net rail bottom','net rail top'}|{f'{n} {s}' for n in ['ground pad','upright','underside rail'] for s in ['left','right']}|{f'topcoat {i:02d} {j:02d}' for i in range(3) for j in range(5)}|{f'net rib {i:02d}' for i in range(19)}
  assert set(parts)==expected,(set(parts)^expected)
  bounds={};volumes={}
  for n,t in parts.items():
   edges={};orient={};v=0
   for tri in t:
    v+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6;verts=[tuple(np.round(x,6)) for x in tri]
    for i in range(3):
     x,y=verts[i],verts[(i+1)%3];e=tuple(sorted((x,y)));edges[e]=edges.get(e,0)+1;orient[e]=orient.get(e,0)+(1 if x<y else -1)
   assert v>1e-9 and all(k==2 for k in edges.values()) and all(k==0 for k in orient.values()),n
   pts=np.unique(np.round(t.reshape(-1,3),6),axis=0);norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None]
   assert len(pts)==8 and all(len(np.unique(pts[:,i]))==2 for i in range(3)) and np.all(np.max(np.abs(norm),axis=1)>.99999),n
   bounds[n]=(t.reshape(-1,3).min(axis=0),t.reshape(-1,3).max(axis=0));volumes[n]=v
  names=sorted(parts);overlaps=[]
  for i,n in enumerate(names):
   for m in names[i+1:]:
    if np.all(np.minimum(bounds[n][1],bounds[m][1])-np.maximum(bounds[n][0],bounds[m][0])>1e-5):overlaps.append([n,m])
  assert not overlaps,overlaps
  # Horizontal or vertical paired surface contacts; rays sample actual triangles.
  graph=[]
  for s in ['left','right']:graph += [(f'upright {s}',f'ground pad {s}',1),(f'underside rail {s}',f'upright {s}',1),('mineral tabletop',f'underside rail {s}',1)]
  graph += [(f'topcoat {i:02d} {j:02d}','mineral tabletop',1) for i in range(3) for j in range(5)]
  graph += [('net rail '+rail,'net post '+s,2) for rail in ['top','bottom'] for s in ['near','far']]
  graph += [(f'net rib {i:02d}','net rail '+rail,1) for i in range(19) for rail in ['top','bottom']]
  graph += [('net post '+s,'mineral tabletop',2) for s in ['near','far']]
  def contact(u,l,axis,removed=False,shift=0):
   lo=np.maximum(bounds[u][0],bounds[l][0]);hi=np.minimum(bounds[u][1],bounds[l][1]);others=[k for k in range(3) if k!=axis]
   if any(hi[k]-lo[k]<1e-6 for k in others):return False
   direction=np.zeros(3);direction[axis]=1
   U=parts[u].copy();U[:,:,axis]+=shift;L=np.empty((0,3,3)) if removed else parts[l]
   for f in [.3,.7]:
    for g in [.3,.7]:
     o=np.zeros(3);o[axis]=-3;o[others[0]]=lo[others[0]]+(hi[others[0]]-lo[others[0]])*f;o[others[1]]=lo[others[1]]+(hi[others[1]]-lo[others[1]])*g
     uu=ray(U,o,direction);ll=ray(L,o,direction)
     if not uu or not ll:return False
     pair=min(((abs(bounds[u][i][axis]-bounds[l][j][axis]),i,j) for i in (0,1) for j in (0,1)))[1:]
     if abs((min(uu),max(uu))[pair[0]]-(min(ll),max(ll))[pair[1]])>1e-5:return False
   return True
  for u,l,axis in graph:
   assert contact(u,l,axis),(u,l);assert not contact(u,l,axis,True);assert not contact(u,l,axis,shift=.03),(u,l,'lift control')
  for s in ['left','right']:
   pad='ground pad '+s;lo,hi=bounds[pad];assert abs(lo[1])<1e-6
   for fx in [.25,.75]:
    for fz in [.25,.75]:
     o=np.array([lo[0]+(hi[0]-lo[0])*fx,-.1,lo[2]+(hi[2]-lo[2])*fz]);hits=ray(parts[pad],o,np.array([0.,1.,0.]));assert hits and abs(min(hits)-.1)<1e-6
  alltri=np.concatenate(list(parts.values()));clear=[]
  def blocked(t,o,d,length):return any(x<length-1e-6 for x in ray(t,o,d))
  for x in [-.5,0,.5]:
   for z in [-.4,0,.4]:
    o=np.array([x,.10,z]);d=np.array([0.,1.,0.]);length=.48
    assert not blocked(alltri,o,d,length);assert ray(parts['mineral tabletop'],o,d)
    fake=parts['mineral tabletop'].copy();fake[:,:,1]-=.4;assert blocked(np.concatenate([alltri,fake]),o,d,length);clear.append([x,z])
  cells=[]
  for i in range(18):
   # glTF Z is negative author Y
   z= -(-.72+(i+.5)*.08);o=np.array([-.15,.83,z]);d=np.array([1.,0.,0.])
   assert not blocked(alltri,o,d,.3),i
   edge=np.array([-.15,.83,-(-.72+i*.08)]);assert blocked(alltri,edge,d,.3)
   fake=parts[f'net rib {i:02d}'].copy();fake[:,:,2]-=.04;assert blocked(np.concatenate([alltri,fake]),o,d,.3);cells.append(i)
  out={'passed':True,'sha256':digest,'inventory':names,'support_graph':graph,'shell_signed_volumes':volumes,'exact_box_positive_overlaps':overlaps,'under_table_samples':clear,'net_cell_samples':cells,'controls':'missing, displacement, actual rib hits and synthetic blockers','limitations':'Finite triangle-ray samples; not physics, certification, or human approval.'}
 except Exception as e:
  a.report.write_text(json.dumps({'passed':False,'sha256':digest,'error':repr(e)},indent=2)+'\n');raise
 a.report.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
