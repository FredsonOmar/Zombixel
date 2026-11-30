from pathlib import Path
import json,struct,hashlib,io
import numpy as np
from PIL import Image,ImageDraw
R=Path('C:/Projects/jogo godot 2'); A=R/'assets/environment_3d/structure_completion_batch/shelter/barricades'; O=R/'output/structure-completion-batch/shelter/barricades'
sha=lambda x:hashlib.sha256(x).hexdigest()
prov=json.loads((R/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8'))
# Locate provenance by asset identity, independent of surrounding JSON layout.
def find(o):
 if isinstance(o,dict):
  if o.get('asset_id')=='wood_planks': yield o
  for v in o.values(): yield from find(v)
 elif isinstance(o,list):
  for v in o: yield from find(v)
p=next(find(prov))
for m in p['maps'].values():
 if 'path' in m: assert sha((R/m['path']).read_bytes())==m['sha256']
records=[]
for family in ('door_barricade','window_barricade'):
 for state in ('stage_1','stage_2','stage_3','broken'):
  ident=family+'_'+state; path=A/(ident+'.glb'); raw=path.read_bytes(); jl=struct.unpack_from('<I',raw,12)[0]; doc=json.loads(raw[20:20+jl]); binary=raw[28+jl:]
  def accessor(index):
   a=doc['accessors'][index]; v=doc['bufferViews'][a['bufferView']]; typ={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]; dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; dt=np.dtype(typ); stride=v.get('byteStride',dt.itemsize*dim); off=v.get('byteOffset',0)+a.get('byteOffset',0); assert off+(a['count']-1)*stride+dt.itemsize*dim<=len(binary)
   return np.ndarray((a['count'],dim),dtype=dt,buffer=binary,offset=off,strides=(stride,dt.itemsize)).copy()
  bad=0; loops=0; tri_count=0
  for mesh in doc['meshes']:
   for prim in mesh['primitives']:
    att=prim['attributes']; pos=accessor(att['POSITION']); uv=accessor(att['TEXCOORD_0']); norm=accessor(att['NORMAL']); tan=accessor(att['TANGENT']); idx=accessor(prim['indices']).reshape(-1,3)
    assert np.isfinite(pos).all() and np.isfinite(uv).all() and np.isfinite(norm).all() and np.isfinite(tan).all() and idx.max()<len(pos)
    for inds in idx:
     tri_count+=1; q=pos[inds]; u=uv[inds]; e1=q[1]-q[0]; e2=q[2]-q[0]; d1=u[1]-u[0]; d2=u[2]-u[0]; det=d1[0]*d2[1]-d1[1]*d2[0]; assert abs(det)>1e-10 and np.linalg.norm(np.cross(e1,e2))>1e-9
     t=(e1*d2[1]-e2*d1[1])/det; b=(e2*d1[0]-e1*d2[0])/det
     for i in inds:
      n=norm[i]; v=tan[i,:3]; w=tan[i,3]; ref=t-n*np.dot(n,t); ref/=np.linalg.norm(ref); loops+=1
      if abs(np.linalg.norm(n)-1)>1e-3 or abs(np.linalg.norm(v)-1)>1e-3 or abs(np.dot(n,v))>1e-3 or np.dot(ref,v)<.99 or abs(abs(w)-1)>1e-3 or np.dot(np.cross(n,v),b)*w<=0: bad+=1
  images=[]
  for im in doc.get('images',[]):
   view=doc['bufferViews'][im['bufferView']]; data=binary[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']]; decoded=Image.open(io.BytesIO(data)); decoded.load(); images.append({'sha256':sha(data),'size':list(decoded.size),'format':decoded.format})
  assert images
  recpath=O/(ident+'.json'); rec=json.loads(recpath.read_text(encoding='utf8')); assert rec['glb_sha256']==sha(raw); png=O/(ident+'.png'); assert rec['render_sha256']==sha(png.read_bytes()); im=Image.open(png); im.load()
  rec['audit']['exported_tangent_basis']={'triangle_loops_checked':loops,'invalid':bad,'triangles_checked':tri_count}; rec['audit']['embedded_decoded_images']=images; rec['audit']['source_texture_hashes_match_project_provenance']=True
  rec['limitations']=[s for s in rec['limitations'] if not s.startswith('Tangent basis calculated')]
  if bad: rec['limitations'].append('Exported tangent basis mismatch: %s of %s loops; needs correction before normal-mapped use'%(bad,loops))
  recpath.write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8'); records.append(rec)
 for s in ('stage_1','stage_2','stage_3'):
  pass
 assert [next(r['boards_or_fragments'] for r in records if r['family']==family and r['state']==s) for s in ('stage_1','stage_2','stage_3')]==[2,4,6]
board=Image.new('RGB',(1600,900),'white'); draw=ImageDraw.Draw(board)
for i,r in enumerate(records):
 im=Image.open(R/r['render']).convert('RGB'); im.thumbnail((390,390)); x=(i%4)*400; y=(i//4)*450; board.paste(im,(x+(400-im.width)//2,y+35)); draw.text((x+8,y+8),r['id'],fill='black')
board.save(O/'contact.png')
(O/'contact.json').write_text(json.dumps({'image':'contact.png','sha256':sha((O/'contact.png').read_bytes()),'entries':[{'id':r['id'],'glb_sha256':r['glb_sha256'],'render_sha256':r['render_sha256']} for r in records]},indent=2),encoding='utf8')
print(json.dumps([{'id':r['id'],'bad_tangent_loops':r['audit']['exported_tangent_basis']['invalid'],'rays_clear':r['sampled_opening']['clear'],'rays_total':r['sampled_opening']['rays'],'boards':r['boards_or_fragments']} for r in records],indent=2))
