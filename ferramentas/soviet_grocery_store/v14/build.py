"""Subtract only reference-excluded conduit, side lamp and its mounting/cage."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp';SOURCE=ROOT/'output/soviet-grocery-store/v13-exterior-finish/candidate-b/soviet_grocery_store_v13.glb';SHA='6a52e5d09b69103787f4d944f735bd504acd562ae35fc133bc512d1bf8d50b50'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
SEGMENTS=[((-6.56,2.40,3.35),(-6.56,-3.39,3.35)),((-6.56,-3.39,3.35),(-4.70,-3.55,3.35)),((-4.70,-3.55,3.35),(-4.61,-3.55,3.84))]
def select(role,world):
 if role=='Dull charcoal painted metal':
  for i,(aa,bb) in enumerate(SEGMENTS):
   a=np.array(aa);b=np.array(bb);delta=b-a;t=((world-a)@delta)/(delta@delta);radial=world-(a+t[:,None]*delta)
   if (t>=-2e-6).all() and (t<=1+2e-6).all() and (np.linalg.norm(radial,axis=1)<=.012002).all():return 'conduit-'+str(i)
  if ((world>=np.array([-6.580002,-.120002,2.989998]))&(world<=np.array([-6.509998,.130002,3.370002]))).all():return 'lamp-mount'
  for i,y in enumerate((-.055,.055)):
   if ((world>=np.array([-6.752002,y-.008002,3.009998]))&(world<=np.array([-6.735998,y+.008002,3.350002]))).all():return 'lamp-cage-'+str(i)
 if role=='Warm frosted lamp and strip' and ((world>=np.array([-6.760002,-.100002,2.979998]))&(world<=np.array([-6.559998,.110002,3.380002]))).all():return 'lamp-diffuser'
 return None

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 raw=SOURCE.read_bytes();assert hashlib.sha256(raw).hexdigest()==SHA;a=Audit(SOURCE);assert not a.run()['errors'];n,kind=struct.unpack_from('<I4s',raw,12);nb,kb=struct.unpack_from('<I4s',raw,20+n);assert kind==b'JSON' and kb==b'BIN\0' and len(raw)==28+n+nb;doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);counts=Counter();removed=[]
 for mi,mesh in enumerate(a.doc['meshes']):
  for pi,p in enumerate(mesh['primitives']):
   role=a.doc['materials'][p['material']]['name'];positions=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);keep=[]
   for t in ids:
    w=positions[t][:,[0,2,1]]*np.array([1,-1,1]);label=select(role,w)
    if label:counts[label]+=1;removed.append({'mesh':mi,'primitive':pi,'indices':t.tolist(),'component':label})
    else:keep.append(t)
   if len(keep)==len(ids):continue
   assert keep,'No empty primitives permitted'
   values=np.array(keep,dtype='<u4').ravel()
   while len(binary)%4:binary.append(0)
   vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':values.nbytes,'target':34963});binary.extend(values.tobytes());ai=len(doc['accessors']);doc['accessors'].append({'bufferView':vi,'componentType':5125,'count':len(values),'type':'SCALAR'});doc['meshes'][mi]['primitives'][pi]['indices']=ai
 assert dict(counts)=={'lamp-diffuser':224,'conduit-0':28,'conduit-1':28,'conduit-2':28,'lamp-mount':108,'lamp-cage-0':20,'lamp-cage-1':20},counts
 doc['buffers'][0]['byteLength']=len(binary);text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4);payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary;out.mkdir(parents=True);model=out/'soviet_grocery_store_v14.glb';model.write_bytes(payload);audit=Audit(model).run();assert not audit['errors'],audit['errors'];meta={'id':'soviet_grocery_store_v14','label':'Mercearia — sem tubo e luminária lateral','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':97,'baseline_sha256':SHA,'removed_components':dict(counts),'removed_triangles':sum(counts.values()),'scope':'User confirmed excluding marked conduit/wiring with small side lamp; remove its mounting and cage. Keep yellow alarm case, fluorescent strips and all other hardware/materials exact.','human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'};model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(out/'removed.json').write_text(json.dumps(removed,indent=2)+'\n');(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V14_OUT',str(BASE/'candidate')))
