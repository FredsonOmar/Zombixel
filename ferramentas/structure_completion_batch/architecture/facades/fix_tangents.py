from pathlib import Path
import sys,struct,math,os
R=Path('C:/Projects/jogo godot 2'); sys.path.insert(0,str(R/'ferramentas/fuel_station')); from validate import Audit
for root in [R/'assets/environment_3d/structure_completion_batch/architecture/facades',R/'output/structure-completion-batch/architecture/facades']:
 for path in root.glob((os.environ['FACADE_ONLY'] if os.environ.get('FACADE_ONLY') else '*')+('__intact.glb' if 'assets' in str(root) else '__second.glb')):
  if '__previous_' in path.name: continue
  raw=bytearray(path.read_bytes()); a=Audit(path); a.container(); a.make_views(); jsonlen=struct.unpack_from('<I',raw,12)[0]; base=12+8+jsonlen+8
  fixed=set()
  for mesh in a.doc['meshes']:
   for p in mesh['primitives']:
    at=p['attributes']; pos=a.accessor(at['POSITION'])[1]; uv=a.accessor(at['TEXCOORD_0'])[1]; ns=a.accessor(at['NORMAL'])[1]; ts=a.accessor(at['TANGENT'])[1]; ix=[x[0] for x in a.accessor(p['indices'])[1]]; signs=set()
    for j in range(0,len(ix),3):
     x,y,z=ix[j:j+3]; e1=[pos[y][k]-pos[x][k] for k in range(3)]; e2=[pos[z][k]-pos[x][k] for k in range(3)]; du1,dv1=[uv[y][k]-uv[x][k] for k in range(2)]; du2,dv2=[uv[z][k]-uv[x][k] for k in range(2)]; det=du1*dv2-dv1*du2; assert abs(det)>1e-12
     t=[(e1[k]*dv2-e2[k]*dv1)/det for k in range(3)]; b=[(e2[k]*du1-e1[k]*du2)/det for k in range(3)]
     for q in (x,y,z):
      n=ns[q]; v=ts[q]; tl=math.sqrt(sum(k*k for k in t)); bl=math.sqrt(sum(k*k for k in b)); assert sum(t[k]*v[k] for k in range(3))/tl>.99
      c=(n[1]*v[2]-n[2]*v[1],n[2]*v[0]-n[0]*v[2],n[0]*v[1]-n[1]*v[0]); s=sum(c[k]*b[k] for k in range(3))*v[3]/bl; assert abs(s)>.99; signs.add(1 if s>0 else -1)
    assert len(signs)==1
    ai=at['TANGENT']
    if signs=={-1} and ai not in fixed:
     acc=a.doc['accessors'][ai]; view=a.doc['bufferViews'][acc['bufferView']]; off=base+view.get('byteOffset',0)+acc.get('byteOffset',0); stride=view.get('byteStride',16)
     for i in range(acc['count']):
      w=struct.unpack_from('<f',raw,off+i*stride+12)[0]; struct.pack_into('<f',raw,off+i*stride+12,-w)
     fixed.add(ai)
  path.write_bytes(raw); print(path.name,'corrected accessors',len(fixed))
