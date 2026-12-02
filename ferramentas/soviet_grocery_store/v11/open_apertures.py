"""Append-only window openings, clipped from existing blocking faces only."""
from pathlib import Path
import copy,hashlib,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE=ROOT/'output/soviet-grocery-store/v11-all-glass'
C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit


def polygon_area(poly):
 if len(poly)<3:return 0.
 points=[p['POSITION'] for p in poly];return sum(np.linalg.norm(np.cross(points[i]-points[0],points[i+1]-points[0]))*.5 for i in range(1,len(points)-1))


def half(poly,axis,bound,greater):
 if not poly:return []
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  av=a['POSITION'][axis]-bound;bv=b['POSITION'][axis]-bound
  ina=av>=0 if greater else av<=0;inb=bv>=0 if greater else bv<=0
  if ina:out.append({k:v.copy() for k,v in a.items()})
  if ina!=inb:
   fraction=av/(av-bv);p={k:a[k]+(b[k]-a[k])*fraction for k in a};p['POSITION'][axis]=bound;out.append(p)
 unique=[]
 for p in out:
  if not unique or not np.array_equal(p['POSITION'],unique[-1]['POSITION']):unique.append(p)
 if len(unique)>1 and np.array_equal(unique[0]['POSITION'],unique[-1]['POSITION']):unique.pop()
 return unique


def subtract(poly,axes,limits):
 inside=poly;pieces=[]
 for axis,lo,hi in zip(axes,limits[::2],limits[1::2]):
  for bound,sense in ((lo,True),(hi,False)):
   outside=half(inside,axis,bound,not sense)
   if polygon_area(outside)>1e-12:pieces.append(outside)
   inside=half(inside,axis,bound,sense)
   if not inside:break
 if polygon_area(inside)<1e-11:return None
 return pieces


def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError('Fresh geometry output required')
 source=ROOT/C['baseline'];data=source.read_bytes()
 if hashlib.sha256(data).hexdigest()!=C['baseline_sha256']:raise RuntimeError('Baseline drift')
 a=Audit(source);ar=a.run()
 if ar['errors']:raise ValueError(ar['errors'])
 n,k=struct.unpack_from('<I4s',data,12);nb,kb=struct.unpack_from('<I4s',data,20+n)
 if k!=b'JSON' or kb!=b'BIN\0' or 28+n+nb!=len(data):raise ValueError('Unexpected GLB chunks')
 result=copy.deepcopy(a.doc);binary=bytearray(data[28+n:])
 cuts=[]
 glass=[]
 for mesh in a.doc['meshes']:
  for p in mesh['primitives']:
   if a.doc['materials'][p['material']]['name'] in (C['old_opaque_glass_material'],C['existing_glass_material']):
    v=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel();glass.extend(v[ids][:,[0,2,1]]*np.array([1,-1,1]))
 glass=np.array(glass)
 for ap in C['apertures_Zup']:
  axis=ap['plane_axis'];uaxis=ap['u_axis'];vaxis=2
  sel=np.abs(glass[:,axis]-ap['plane'])<1e-6
  pane=glass[sel]
  pane=pane[(pane[:,uaxis]>=ap['u'][0]-1e-6)&(pane[:,uaxis]<=ap['u'][1]+1e-6)&(pane[:,2]>=ap['v'][0]-1e-6)&(pane[:,2]<=ap['v'][1]+1e-6)]
  if len(pane)!=6:raise ValueError('Expected one existing pane '+ap['id'])
  limits=[float(pane[:,uaxis].min()),float(pane[:,uaxis].max()),float(pane[:,2].min()),float(pane[:,2].max())]
  cuts.append({'id':ap['id']+'_backing','role':ap['blocking_role'],'bounds':ap['blocking_bounds'],'axis':axis,'uaxis':uaxis,'limits':limits,'planes':set(),'removed_triangles':0,'new_clipped_triangles':0,'reveal_triangles':0})
  if 'wall_role' in ap:cuts.append({'id':ap['id']+'_wall','role':ap['wall_role'],'bounds':ap['wall_bounds'],'axis':axis,'uaxis':uaxis,'limits':limits,'planes':set(),'removed_triangles':0,'new_clipped_triangles':0,'reveal_triangles':0})
 def append_accessor(values,kind):
  arr=np.asarray(values,dtype='<f4' if kind!='SCALAR' else '<u4')
  while len(binary)%4:binary.append(0)
  vi=len(result['bufferViews']);result['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':arr.nbytes,'target':34963 if kind=='SCALAR' else 34962});binary.extend(arr.tobytes())
  idx=len(result['accessors']);acc={'bufferView':vi,'componentType':5125 if kind=='SCALAR' else 5126,'count':len(arr),'type':kind}
  if kind=='VEC3':acc.update({'min':arr.min(0).astype(float).tolist(),'max':arr.max(0).astype(float).tolist()})
  result['accessors'].append(acc);return idx
 additions={}
 def emit(poly,key,cut,field):
  bucket=additions.setdefault(key,[])
  for i in range(1,len(poly)-1):
   tri=[poly[0],poly[i],poly[i+1]]
   p=np.array([q['POSITION'] for q in tri],dtype=np.float32).astype(float)
   if np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))<=1e-12:continue
   bucket.extend(tri);cut[field]+=1
 for mi,mesh in enumerate(a.doc['meshes']):
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name'];scopes=[c for c in cuts if c['role']==role]
   if not scopes:continue
   arrays={k:np.array(a.accessor(v)[1],dtype=float) for k,v in p['attributes'].items()};ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);keep=[]
   for indices in ids:
    tri=arrays['POSITION'][indices];world=tri[:,[0,2,1]]*np.array([1,-1,1]);replacement=None;chosen=None
    for cut in scopes:
     lo,hi=np.array(cut['bounds'][0]),np.array(cut['bounds'][1])
     if not ((world>=lo-8e-7)&(world<=hi+8e-7)).all():continue
     axis=cut['axis'];uaxis=cut['uaxis']
     if float(np.ptp(world[:,axis]))>1e-7:continue
     bounds=cut['limits']
     if world[:,uaxis].max()<=bounds[0] or world[:,uaxis].min()>=bounds[1] or world[:,2].max()<=bounds[2] or world[:,2].min()>=bounds[3]:continue
     polygon=[]
     for vertex in indices:
      corner={k:arr[vertex].copy() for k,arr in arrays.items()};corner['POSITION']=corner['POSITION'][[0,2,1]]*np.array([1,-1,1]);polygon.append(corner)
     pieces=subtract(polygon,[uaxis,2],bounds)
     if pieces is None:continue
     for poly in pieces:
      for corner in poly:corner['POSITION']=corner['POSITION'][[0,2,1]]*np.array([1,1,-1])
     replacement=pieces;chosen=cut;cut['planes'].add(float(world[0,axis]));cut['removed_triangles']+=1;cut['key']=(mi,pi);break
    if chosen is None:keep.append(indices)
    else:
     for poly in replacement:emit(poly,(mi,pi),chosen,'new_clipped_triangles')
   if len(keep)!=len(ids):
    if not keep:raise ValueError('A whole primitive unexpectedly removed')
    result['meshes'][mi]['primitives'][pi]['indices']=append_accessor(np.array(keep).ravel(),'SCALAR')
 for cut in cuts:
  if len(cut['planes'])!=2 or cut['removed_triangles']!=4:raise ValueError('Expected two original planar face pairs: '+repr(cut))
  d0,d1=sorted(cut['planes']);u0,u1,z0,z1=cut['limits'];axis=cut['axis'];uaxis=cut['uaxis'];key=cut['key']
  def vertex(u,d,z):
   w=np.zeros(3);w[axis]=d;w[uaxis]=u;w[2]=z;return w
  nominal=[([vertex(u0,d0,z0),vertex(u0,d1,z0),vertex(u0,d1,z1),vertex(u0,d0,z1)],uaxis,1),([vertex(u1,d0,z0),vertex(u1,d0,z1),vertex(u1,d1,z1),vertex(u1,d1,z0)],uaxis,-1),([vertex(u0,d0,z0),vertex(u1,d0,z0),vertex(u1,d1,z0),vertex(u0,d1,z0)],2,1),([vertex(u0,d0,z1),vertex(u0,d1,z1),vertex(u1,d1,z1),vertex(u1,d0,z1)],2,-1)]
  for points,normal_axis,sign in nominal:
   nw=np.zeros(3);nw[normal_axis]=sign
   if np.dot(np.cross(points[1]-points[0],points[2]-points[0]),nw)<0:points.reverse()
   normal=nw[[0,2,1]]*np.array([1,1,-1]);pts=[v[[0,2,1]]*np.array([1,1,-1]) for v in points]
   uv=[]
   for v in points:
    if abs(nw[2])>.6:u,w=v[0]+6.5,v[1]+3.4
    elif abs(nw[0])>.6:u,w=v[1]+6.5,v[2]
    else:u,w=v[0]+6.5,v[2]
    uv.append(np.array([u/13,w/6]))
   e1=pts[1]-pts[0];e2=pts[2]-pts[0];du=uv[1]-uv[0];dv=uv[2]-uv[0];det=du[0]*dv[1]-du[1]*dv[0]
   if abs(det)<1e-12:raise ValueError('Reveal UV degeneracy')
   tangent=(e1*dv[1]-e2*du[1])/det;tangent-=normal*np.dot(tangent,normal);tangent/=np.linalg.norm(tangent);bitangent=(e2*du[0]-e1*dv[0])/det;w=1 if np.dot(np.cross(normal,tangent),bitangent)>0 else -1
   poly=[{'POSITION':p,'NORMAL':normal.copy(),'TEXCOORD_0':v,'TANGENT':np.r_[tangent,w]} for p,v in zip(pts,uv)];emit(poly,key,cut,'reveal_triangles')
 for (mi,pi),corners in additions.items():
  original=a.doc['meshes'][mi]['primitives'][pi];attrs={}
  for name in original['attributes']:
   if name not in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'):raise ValueError('Unexpected source attribute')
   kind='VEC2' if name=='TEXCOORD_0' else 'VEC4' if name=='TANGENT' else 'VEC3';attrs[name]=append_accessor([c[name] for c in corners],kind)
  p=copy.deepcopy(original);p['attributes']=attrs;p['indices']=append_accessor(np.arange(len(corners)),'SCALAR');result['meshes'][mi]['primitives'].append(p)
 result['buffers'][0]['byteLength']=len(binary);text=json.dumps(result,separators=(',',':'),ensure_ascii=False).encode('utf-8');text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4)
 payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 out.mkdir(parents=True);model=out/'model.glb'
 with model.open('xb') as f:f.write(payload)
 audit=Audit(model).run();(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
 for cut in cuts:cut['planes']=sorted(cut['planes']);cut.pop('key',None)
 report={'model':model.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(payload).hexdigest(),'baseline_sha256':C['baseline_sha256'],'cuts':cuts,'statistics':audit['statistics'],'errors':audit['errors'],'method':'Clip only blocking planar faces within existing pane footprints, retaining exact unrelated indices/corners and adding inward facing window reveals; append-only resource storage.'}
 (out/'geometry-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
 if audit['errors']:raise RuntimeError(audit['errors'])
if __name__=='__main__':build(os.environ.get('GROCERY_V11_GEOMETRY_OUT',str(BASE/'geometry-a')))
