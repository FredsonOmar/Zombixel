"""Independent surface/material observer; same shell, white inside, red outside."""
from pathlib import Path
from collections import Counter
import copy,hashlib,io,json,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v12-white-interior'
OLD=ROOT/'output/soviet-grocery-store/v11-all-glass/candidate/soviet_grocery_store_v11.glb'
MODEL=BASE/'candidate-a/soviet_grocery_store_v12.glb'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
WHITE='Textured weathered mineral plaster'
ARCH={'Textured worn terracotta paint','Textured stained cast concrete','Closed dark backing',WHITE}
ALLOWED_NODES={'Grocery - Textured worn terracotta paint','Grocery - Textured stained cast concrete','Grocery - Closed dark backing'}

def records(a):
 out=Counter()
 for n in a.doc['nodes']:
  for p in a.doc['meshes'][n['mesh']]['primitives']:
   role=a.doc['materials'][p['material']]['name'];attrs={k:a.accessor(v)[1] for k,v in sorted(p['attributes'].items())};ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel()
   for j in range(0,len(ids),3):
    cs=[tuple((k,tuple(v[i])) for k,v in attrs.items()) for i in ids[j:j+3]];key=min(tuple(cs[i:]+cs[:i]) for i in range(3));out[(n['name'],role,key)]+=1
 return out

def position(k):return np.array([dict(c)['POSITION'] for c in k[2]],dtype=float)
def area(k):
 p=position(k);return float(np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))*.5)

def overlap_unit_triangle(poly):
 # Independent 2D intersection, not the producer's 3D clipping helper.
 for evaluate in (lambda p:p[0],lambda p:p[1],lambda p:1-p[0]-p[1]):
  out=[]
  if not poly:return 0.
  last=poly[-1];ld=evaluate(last)
  for point in poly:
   distance=evaluate(point)
   if (ld>=0)!=(distance>=0):out.append(last+(point-last)*(ld/(ld-distance)))
   if distance>=0:out.append(point)
   last=point;ld=distance
  poly=out
 if len(poly)<3:return 0.
 p=np.array(poly);return abs(float(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1))))*.5

def scene_triangles(a):
 tris=[];roles=[]
 for n in a.doc['nodes']:
  for p in a.doc['meshes'][n['mesh']]['primitives']:
   role=a.doc['materials'][p['material']]['name']
   if role not in ARCH:continue
   v=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);tris.extend(v[ids]);roles.extend([role]*len(ids))
 return np.array(tris),roles

def first_hit(data,o,d):
 tri,roles=data;o=np.array(o);d=np.array(d);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];pv=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,pv);ok=np.abs(det)>1e-10;inv=np.zeros(len(det));inv[ok]=1/det[ok];tv=o-tri[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;q=np.cross(tv,e1);v=(q@d)*inv;t=np.einsum('ij,ij->i',e2,q)*inv;indices=np.where(ok&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(t>1e-7))[0]
 if not len(indices):return None
 idx=indices[np.argmin(t[indices])];return {'role':roles[idx],'distance':float(t[idx])}

class InteriorChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=Audit(OLD);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run();cls.old=records(cls.a);cls.new=records(cls.b);cls.removed=cls.old-cls.new;cls.added=cls.new-cls.old;cls.before_scene=scene_triangles(cls.a);cls.after_scene=scene_triangles(cls.b)
 def test_resource_audit_and_no_new_geometry_nodes(self):
  self.assertEqual(self.rb['errors'],[]);self.assertEqual(self.rb['statistics']['degenerate_triangles'],0)
  for key in ('nodes','scenes','scene','asset','extensionsUsed','extensionsRequired'):self.assertEqual(self.a.doc.get(key),self.b.doc.get(key))
 def test_existing_white_material_and_all_images_exact_no_new_materials(self):
  for key in ('materials','images','textures','samplers'):self.assertEqual(self.a.doc[key],self.b.doc[key])
  for old,new in zip(self.a.doc['images'],self.b.doc['images']):
   x=bytes(self.a.view(old['bufferView'])[0]);y=bytes(self.b.view(new['bufferView'])[0]);self.assertEqual(x,y)
   with Image.open(io.BytesIO(y)) as im:im.load()
 def test_original_BIN_and_resource_definitions_retained(self):
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
  for key in ('accessors','bufferViews'):self.assertEqual(self.a.doc[key],self.b.doc[key][:len(self.a.doc[key])])
 def test_glass_frames_pull_sign_notices_and_all_other_nodes_exact(self):
  before=Counter({k:v for k,v in self.old.items() if k[0] not in ALLOWED_NODES});after=Counter({k:v for k,v in self.new.items() if k[0] not in ALLOWED_NODES});self.assertEqual(before,after)
  self.assertTrue(all(k[0] in ALLOWED_NODES for k in self.removed));self.assertTrue(all(k[0] in ALLOWED_NODES for k in self.added))
 def test_reassignment_only_to_existing_white_and_inside_boundary(self):
  for k in self.added:
   if k[1]!=WHITE:continue
   p=position(k)[:,[0,2,1]]*np.array([1,-1,1]);self.assertTrue(((p>=np.array([-6.27,-3.40,.34])-2e-6)&(p<=np.array([6.28,3.21,4.26])+2e-6)).all())
  self.assertTrue(any(k[1]==WHITE for k in self.added))
 def test_surface_area_preserved_separately_for_each_architectural_node(self):
  for name in ALLOWED_NODES:
   before=sum(area(k)*v for k,v in self.old.items() if k[0]==name);after=sum(area(k)*v for k,v in self.new.items() if k[0]==name);self.assertAlmostEqual(before,after,delta=.0002)
 def test_every_new_triangle_lies_on_one_old_triangle_and_retains_interpolated_channels(self):
  sources=list(self.removed);srcpos=np.array([position(k) for k in sources]);name_array=np.array([k[0] for k in sources]);v0=srcpos[:,0];e1=srcpos[:,1]-v0;e2=srcpos[:,2]-v0;norm=np.cross(e1,e2);normlen=np.linalg.norm(norm,axis=1);dot00=np.einsum('ij,ij->i',e1,e1);dot01=np.einsum('ij,ij->i',e1,e2);dot11=np.einsum('ij,ij->i',e2,e2);den=dot00*dot11-dot01*dot01
  for key,count in self.added.items():
   p=position(key);tv=p[None,:,:]-v0[:,None,:];dot20=np.einsum('ijk,ik->ij',tv,e1);dot21=np.einsum('ijk,ik->ij',tv,e2);b=(dot11[:,None]*dot20-dot01[:,None]*dot21)/den[:,None];c=(dot00[:,None]*dot21-dot01[:,None]*dot20)/den[:,None];weights=np.stack([1-b-c,b,c],axis=2);distance=np.abs(np.einsum('ijk,ik->ij',tv,norm))/normlen[:,None]
   valid=(name_array==key[0])&(distance.max(1)<2e-6)&(weights.min(axis=(1,2))>=-.002)&(weights.max(axis=(1,2))<=1.002)
   candidates=np.where(valid)[0];self.assertTrue(len(candidates),f'New surface outside original shell: {key[:2]}')
   # An adjacent bevel triangle can be within FLOAT epsilon of this corner.
   # Attribute to the best containing source, not the first permissive match.
   candidates=sorted(candidates,key=lambda i:(max(0.,-weights[i].min(),weights[i].max()-1),distance[i].max()))
   matched=None
   for idx in candidates:
    source=sources[idx]
    if key[1] not in (source[1],WHITE):continue
    if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),norm[idx])<=0:continue
    good=True
    for attr in dict(source[2][0]):
     oldvals=np.array([dict(v)[attr] for v in source[2]]);newvals=np.array([dict(v)[attr] for v in key[2]]);expected=weights[idx]@oldvals
     if not np.allclose(newvals,expected,rtol=0,atol=2e-6 if attr=='POSITION' else 2e-5):good=False;break
    if good:matched=idx;break
   self.assertIsNotNone(matched,'Non-position channel or winding changed while clipping')
 def test_coverage_multiplicity_preserved_with_existing_overlapping_cheek_and_lower_wall_faces(self):
  sources=list(self.removed);before=np.array([position(k) for k in sources]);added=list(self.added);after=np.array([position(k) for k in added]);before_names=np.array([k[0] for k in sources]);after_names=np.array([k[0] for k in added])
  # The source cheek/lower-wall side faces overlap at x=-1.600000143 and
  # x=-3.85. Unique greedy source attribution is not defined there. Integrate
  # oriented coplanar overlap against EACH old triangle, counting multiplicity.
  for key in sources:
   p=position(key);v0=p[0];e1=p[1]-v0;e2=p[2]-v0;n=np.cross(e1,e2);length=np.linalg.norm(n);d00=e1@e1;d01=e1@e2;d11=e2@e2;den=d00*d11-d01*d01;totals=[]
   for triangles,names,keys,counter in ((before,before_names,sources,self.removed),(after,after_names,added,self.added)):
    # The plane-distance budget already defines FLOAT coplanarity. Adding a
    # separate angular cutoff wrongly rejected a 0.17-micrometre rounded bevel
    # (cosine 0.99999998855). Preserve winding; channel normals are checked above.
    tv=triangles-v0;distance=np.abs(tv@n)/length;other_normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]);cosine=(other_normals@n)/(np.linalg.norm(other_normals,axis=1)*length);indices=np.where((names==key[0])&(distance.max(1)<2e-6)&(cosine>0))[0];total=0.
    for index in indices:
     dot20=tv[index]@e1;dot21=tv[index]@e2;b=(d11*dot20-d01*dot21)/den;c=(d00*dot21-d01*dot20)/den
     total+=overlap_unit_triangle(list(np.stack([b,c],axis=1)))*length*counter[keys[index]]
    totals.append(total)
   self.assertAlmostEqual(totals[0],totals[1],delta=.00002,msg=f'Oriented coverage changed for {key[:2]} {p.tolist()}')
 def test_baseline_RED_front_wall_candidate_GREEN_same_white(self):
  old=first_hit(self.before_scene,[2.7,4.0,0],[0,0,1]);new=first_hit(self.after_scene,[2.7,4.0,0],[0,0,1]);self.assertEqual(old['role'],'Textured worn terracotta paint');self.assertEqual(new['role'],WHITE)
 def test_interior_wall_floor_and_ceiling_first_hit_samples_white(self):
  samples=[]
  for x in (-5.5,-4.1,-.1,1.62,3.86,6.12):
   for height in (.5,1.12,3.75,4.10):samples.append(([x,height,0],[0,0,1]))
  for x in (-5.5,-3,0,3,5.5):
   for depth in (-2,0,2):
    samples.append(([x,2.2,depth],[0,-1,0]));samples.append(([x,2.2,depth],[0,1,0]))
  for height in (1.,2.3,3.8):
   for depth in (-2.6,0,2):samples.extend([([0,height,depth],[1,0,0]),([0,height,depth],[-1,0,0]),([0,height,depth],[0,0,-1])])
  for origin,direction in samples:
   hit=first_hit(self.after_scene,origin,direction);self.assertIsNotNone(hit,f'Unexpected architectural hole {origin,direction}');self.assertEqual(hit['role'],WHITE,f'Nonwhite inside surface {origin,direction,hit}')
 def test_exterior_facing_materials_unchanged_at_fixed_probes(self):
  for x in (-5.8,-4.3,-.1,2.7,5.5):
   for height in (.8,3.95):
    a=first_hit(self.before_scene,[x,height,6],[0,0,-1]);b=first_hit(self.after_scene,[x,height,6],[0,0,-1]);self.assertEqual(a,b)
  for x in (-5,0,5):self.assertEqual(first_hit(self.before_scene,[x,6,0],[0,-1,0]),first_hit(self.after_scene,[x,6,0],[0,-1,0]))
 def test_baseline_model_bytes_unchanged(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'742056b3331adf0e1c73988acd445c35b82901462b5d1210907f6e151bb20ae1')

if __name__=='__main__':
 destination=BASE/'preservation-final-c.json'
 if destination.exists():raise FileExistsError(destination)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(InteriorChecks))
 doc={'tests':r.testsRun,'passed':r.wasSuccessful(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':InteriorChecks.rb['statistics'],'removed_records':sum(InteriorChecks.removed.values()),'added_records':sum(InteriorChecks.added.values()),'limits':'Unchanged source surfaces within 2 micrometre FLOAT interpolation budget, exact unrelated triangle-corner records, finite material first-hit samples. Not native Godot integration or reference reconstruction.'}
 destination.write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8');print(json.dumps(doc))
 if not r.wasSuccessful():raise SystemExit(1)
