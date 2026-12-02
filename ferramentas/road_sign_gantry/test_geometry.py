"""Checks exported transforms, supported joints, open web and embedded artwork."""
from pathlib import Path
import hashlib,importlib.util,json,struct,io
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];O=R/'output/road-sign-gantry'
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
H=load('gantry_helpers',R/'ferramentas/plaza_clock_tower/roof_check.py');A=load('gantry_audit',R/'ferramentas/roadside_return_point/audit.py')
def bounds(t):
 p=t.reshape(-1,3);return p.min(axis=0),p.max(axis=0)
def touching(a,b):
 lo,hi=bounds(a);l,h=bounds(b);return bool(np.all(hi+1e-5>=l) and np.all(h+1e-5>=lo))
def main():
 path=O/'corrected.glb';raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();a=A.RoadAudit(path);result=a.run();assert result['status']=='PASS' and not result['warnings'] and not result['errors'];parts=H.transformed_parts(a)
 joints=[]
 def joint(x,y):
  assert touching(parts[x],parts[y]),(x,y,bounds(parts[x]),bounds(parts[y]));joints.append([x,y])
 for i in range(2):
  for x,y in [('Pad','Footplate'),('Footplate','Post')]:joint(x+str(i),y+str(i))
  joint('Post'+str(i),'Cross'+('0' if i==0 else '6')+'_4.36')
  for j in range(2):
   joint('Panel'+str(i),'PanelHanger%d_%d'%(i,j));joint('PanelHanger%d_%d'%(i,j),'Bracket%d_%d'%(i,j));joint('Bracket%d_%d'%(i,j),'Chord0_0')
 # Contacts are axis-aligned boxes except chord, whose rotation produces the same axis-aligned solid.
 try:assert touching(parts['Post0']+np.array([0,.1,0]),parts['Footplate0'])
 except AssertionError:pass
 else:raise AssertionError('floating post control accepted')
 alltri=np.concatenate(list(parts.values()));clear=[];blocked=[]
 def is_clear(tri,x,y):
  hits=H.ray_hits(tri,np.array([x,y,-1.]),np.array([0.,0.,1.]));return not any(t<=2 for t in hits)
 for x in np.linspace(-3.4,3.4,18):
  for y in (4.53,4.68,4.83):
   (clear if is_clear(alltri,float(x),y) else blocked).append([float(x),y])
 assert len(clear)>=8 and len(blocked)>=8,(len(clear),len(blocked))
 cap=np.array([[[-4,4.4,0],[4,4.4,0],[4,4.95,0]],[[-4,4.4,0],[4,4.95,0],[-4,4.95,0]]]);capped=np.concatenate([alltri,cap]);assert all(not is_clear(capped,*p) for p in clear)
 n=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+n]);base=28+n;textures=[]
 for i,name in enumerate(('town','industry')):
  node=next(x for x in doc['nodes'] if x.get('name')=='Panel'+str(i));mesh=doc['meshes'][node['mesh']];matidx=next(p['material'] for p in mesh['primitives'] if doc['materials'][p['material']].get('name')=='Printed '+name);mat=doc['materials'][matidx];tex=doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']];im=doc['images'][tex['source']];v=doc['bufferViews'][im['bufferView']];blob=raw[base+v.get('byteOffset',0):base+v.get('byteOffset',0)+v['byteLength']];source=(O/(name+'.png')).read_bytes();Image.open(io.BytesIO(blob)).load();assert blob==source,(name,hashlib.sha256(blob).hexdigest(),hashlib.sha256(source).hexdigest());textures.append({'panel':node['name'],'material':mat['name'],'embedded_sha256':hashlib.sha256(blob).hexdigest(),'source_sha256':hashlib.sha256(source).hexdigest()})
 report={'status':'PASS','model_sha256':digest,'joints_axis_aligned_box_bounds':joints,'floating_post_control_rejected':True,'full_assembly_open_web_clear_samples':clear,'blocked_samples':len(blocked),'synthetic_cap_control_rejected':True,'texture_linkage_and_exact_bytes':textures,'limitations':['Finite rays and axis-aligned box contacts are not structural, collision, self-intersection, engine or human acceptance.']};(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS joints',len(joints),'open rays',len(clear),'blocked',len(blocked),'textures',len(textures))
if __name__=='__main__':main()
