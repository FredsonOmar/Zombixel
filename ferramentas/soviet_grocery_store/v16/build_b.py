"""Replace only three front grilles with irregular continuous wire paths."""
from pathlib import Path
from collections import Counter
import copy,hashlib,json,math,os,struct,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;BASE=ROOT/'output/soviet-grocery-store/v16-grilles';C=json.loads((HERE/'revision.json').read_text(encoding='utf-8'));sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BAYS=C['openings_Zup'];ROLE='Worn steel rails and grille'
def world(p):return np.asarray(p)[:,[0,2,1]]*np.array([1,-1,1])
def gltf(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,1,-1])
def panel(p):
 for i,(a,b) in enumerate(BAYS):
  if ((p>=np.array([a+.057998,-3.537002,1.372998]))&(p<=np.array([b-.057998,-3.522998,3.467002]))).all():return i
 return None

def paths(i):
 a,b=BAYS[i];width=b-a-.13;height=2.08;cx=(a+b)/2;rng=np.random.default_rng(16031+i*101);anchors=[]
 for _ in range(8):anchors.append((rng.uniform(.12,.88),rng.uniform(.10,.90),rng.uniform(.13,.32),rng.uniform(.14,.34),rng.uniform(-.09,.09),rng.uniform(-.075,.075),rng.uniform(-.016,.016)))
 result=[]
 for rising in (-1,1):
  slope=1.58*rising
  for index in range(-14,15):
   intercept=index*.37;points=[]
   for u in (-width/2,width/2):
    v=slope*u+intercept
    if -height/2<=v<=height/2:points.append((u,v))
   for v in (-height/2,height/2):
    u=(v-intercept)/slope
    if -width/2<u<width/2:points.append((u,v))
   if len(points)!=2:continue
   p,q=np.array(points[0]),np.array(points[1]);segments=max(1,int(np.linalg.norm(q-p)/.19));chain=[]
   wire_rng=np.random.default_rng(16700+i*1000+(rising+1)*100+index+14)
   bends=[(wire_rng.uniform(.13,.87),wire_rng.uniform(.07,.16),wire_rng.uniform(-.045,.045)) for _ in range(4)]
   perpendicular=np.array([-(q-p)[1],0.,(q-p)[0]]);perpendicular/=np.linalg.norm(perpendicular)
   for j in range(segments+1):
    t=j/segments;u,v=p*(1-t)+q*t;s=(u+width/2)/width;h=(v+height/2)/height;fade=math.sin(math.pi*s)**2*math.sin(math.pi*h)**2;delta=np.zeros(3)
    for x,z,sx,sz,dx,dz,dy in anchors:
     influence=math.exp(-((s-x)/sx)**2-((h-z)/sz)**2);delta+=influence*np.array([dx,dy,dz])
    delta*=fade
    # Independent, aperiodic bends along each wire, tapered at the same fixed
    # endpoints. Broad shared drift alone made trial B too regular/straight.
    local=sum(amplitude*math.exp(-((t-center)/spread)**2) for center,spread,amplitude in bends)
    delta+=perpendicular*local*math.sin(math.pi*t)**2
    length=np.linalg.norm(delta)
    if length>.055:delta*=.055/length
    if j in (0,segments):delta*=0
    chain.append(np.array([cx+u,-3.53,2.42+v])+delta)
   result.append({'rising':rising,'index':index,'segments':segments,'points':chain})
 return result

def tube_triangles(a,b,r=.0055):
 axis=b-a;axis/=np.linalg.norm(axis);helper=np.array([0,0,1.]) if abs(axis[2])<.9 else np.array([1.,0,0]);u=np.cross(helper,axis);u/=np.linalg.norm(u);v=np.cross(axis,u);ring=np.array([math.cos(j*math.pi/3)*u+math.sin(j*math.pi/3)*v for j in range(6)]);left=a+r*ring;right=b+r*ring;result=[]
 def tri(points,n,t,hand,uv):result.append((gltf(np.array(points)),gltf(np.array([n,n,n])),np.concatenate([gltf(np.array([t,t,t])),np.full((3,1),hand)],axis=1),np.array(uv)))
 for j in range(6):
  k=(j+1)%6;p=[left[j],left[k],right[k],right[j]];n=np.cross(p[1]-p[0],p[3]-p[0]);n/=np.linalg.norm(n);t=p[1]-p[0];t/=np.linalg.norm(t)
  if np.dot(n,ring[j]+ring[k])<0:raise RuntimeError('Side winding error')
  tri([p[0],p[1],p[2]],n,t,1,[(0,0),(1,0),(1,1)]);tri([p[0],p[2],p[3]],n,t,1,[(0,0),(1,1),(0,1)])
 for ringpoints,normal,hand,reverse in ((left,-axis,-1,True),(right,axis,1,False)):
  uv=[((float((p-a)@u)/r+1)/2,(float((p-a)@v)/r+1)/2) for p in ringpoints]
  for j in range(1,5):
   ix=[0,j+1,j] if reverse else [0,j,j+1];tri([ringpoints[k] for k in ix],normal,u,hand,[uv[k] for k in ix])
 return result

def build(out):
 out=Path(out).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 source=ROOT/C['baseline'];raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==C['baseline_sha256'];a=Audit(source);assert not a.run()['errors'];n,k=struct.unpack_from('<I4s',raw,12);nb,kb=struct.unpack_from('<I4s',raw,20+n);assert k==b'JSON' and kb==b'BIN\0' and len(raw)==28+n+nb;doc=copy.deepcopy(a.doc);binary=bytearray(raw[28+n:]);removed=Counter();changed=[];material=next(i for i,m in enumerate(doc['materials']) if m['name']==ROLE)
 def append(data,kind):
  arr=np.asarray(data,dtype='<u4' if kind=='SCALAR' else '<f4')
  while len(binary)%4:binary.append(0)
  vi=len(doc['bufferViews']);doc['bufferViews'].append({'buffer':0,'byteOffset':len(binary),'byteLength':arr.nbytes,'target':34963 if kind=='SCALAR' else 34962});binary.extend(arr.tobytes());idx=len(doc['accessors']);ac={'bufferView':vi,'componentType':5125 if kind=='SCALAR' else 5126,'count':len(arr),'type':kind}
  if kind=='VEC3':ac.update({'min':arr.min(0).astype(float).tolist(),'max':arr.max(0).astype(float).tolist()})
  doc['accessors'].append(ac);return idx
 for mi,mesh in enumerate(a.doc['meshes']):
  for pi,p in enumerate(mesh['primitives']):
   if p['material']!=material:continue
   positions=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);keep=[]
   for t in ids:
    i=panel(world(positions[t]))
    if i is None:keep.append(t)
    else:removed[str(i+1)]+=1
   if len(keep)==len(ids):continue
   assert keep;doc['meshes'][mi]['primitives'][pi]['indices']=append(np.array(keep).ravel(),'SCALAR');changed.append((mi,pi))
 assert changed==[(9,0)] and dict(removed)=={'1':4000,'2':4000,'3':4000},removed
 ledger=[];geometry=[]
 for i in range(3):
  chains=paths(i);triangles=[]
  for chain in chains:
   for aa,bb in zip(chain['points'],chain['points'][1:]):triangles.extend(tube_triangles(aa,bb))
  assert len(triangles)==4000
  attrs={name:append(np.concatenate([t[j] for t in triangles]),kind) for j,(name,kind) in enumerate((('POSITION','VEC3'),('NORMAL','VEC3'),('TANGENT','VEC4'),('TEXCOORD_0','VEC2')))};doc['meshes'][9]['primitives'].append({'attributes':attrs,'indices':append(np.arange(len(triangles)*3),'SCALAR'),'material':material,'mode':4});ledger.append({'panel':i+1,'chains':[{'slope_direction':c['rising'],'line_index':c['index'],'segments':c['segments'],'points_Zup':[p.tolist() for p in c['points']]} for c in chains],'rod_segments':sum(c['segments'] for c in chains),'triangles':len(triangles)});geometry.append(attrs)
 doc['buffers'][0]['byteLength']=len(binary)
 text=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();text+=b' '*(-len(text)%4);binary+=b'\0'*(-len(binary)%4)
 payload=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 out.mkdir(parents=True);model=out/'soviet_grocery_store_v16.glb';model.write_bytes(payload);audit=Audit(model).run();assert not audit['errors'],audit['errors'];meta={'id':'soviet_grocery_store_v16','label':'Mercearia — grades menos repetitivas','sha256':hashlib.sha256(payload).hexdigest(),**audit['statistics'],'render_mesh_instances':128,'baseline_sha256':C['baseline_sha256'],'removed_triangles':12000,'new_triangles':12000,'wire_radius':.0055,'source_segments_per_panel':200,'scope':'Three front grilles rebuilt from unchanged straight nominal line endpoints; repeated old per-segment sine removed. Asymmetric shared pulls plus independently seeded local wire bends taper to zero at fixed endpoints. Slightly finer artistic wire gauge. Same 600 rod segments, material and total triangle count; three extra primitives within original mesh, no new nodes.','human_visual_acceptance':'pending','engine_gameplay_integration':'not_authorized'};model.with_suffix('.asset.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(out/'paths.json').write_text(json.dumps(ledger,indent=2)+'\n');(out/'glb-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(meta,ensure_ascii=False))
if __name__=='__main__':build(os.environ.get('GROCERY_V16_OUT',str(BASE/'candidate-c')))
