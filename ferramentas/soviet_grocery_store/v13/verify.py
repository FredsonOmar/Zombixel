"""Independent exterior binding and exact whole-shape/interior preservation QA."""
from pathlib import Path
from collections import Counter
import copy,hashlib,importlib.util,json,os,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v13-exterior-finish';OLD=ROOT/'output/soviet-grocery-store/v12-white-interior/candidate-a/soviet_grocery_store_v12.glb';MODEL=Path(os.environ.get('GROCERY_V13_MODEL',str(BASE/'candidate-b/soviet_grocery_store_v13.glb')))
spec=importlib.util.spec_from_file_location('retained_readonly_observer',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py');previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
Audit=previous.Audit
ROLES={'concrete_vertical':'Textured stained cast concrete','concrete_horizontal':'Textured stained cast concrete','concrete_soffit':'Textured stained cast concrete','plaster_front':'Textured weathered mineral plaster','plaster_side':'Textured weathered mineral plaster','plaster_plain':'Textured weathered mineral plaster','red_front':'Textured worn terracotta paint','red_side':'Textured worn terracotta paint'}
EXPECTED={'concrete_soffit':273,'concrete_vertical':1009,'concrete_horizontal':277,'plaster_side':120,'plaster_plain':198,'plaster_front':256,'red_side':66,'red_front':453}

def world(k):return previous.position(k)[:,[0,2,1]]*np.array([1,-1,1])
def normal(k):
 p=world(k);n=np.cross(p[1]-p[0],p[2]-p[0]);return n/np.linalg.norm(n)
def selected_source(k):
 if k[1] in ('Textured worn terracotta paint','Textured stained cast concrete'):return True
 if k[1]!='Textured weathered mineral plaster' or k[0]!='Grocery - Textured weathered mineral plaster':return False
 p=world(k);n=normal(k)
 return (p[:,1].max()<=-3.40 and n[1]<-.01) or (p[:,0].max()<=-6.49 and n[0]<-.01) or (p[:,0].min()>=6.49 and n[0]>.01) or (p[:,1].min()>=3.35 and n[1]>.01)
def normalized(k):
 if not k[1].startswith('V13 Exterior '):return k
 name=k[1][13:];role=ROLES[name];corners=[tuple((field,values) for field,values in c if field!='TEXCOORD_1') for c in k[2]];corners=min(tuple(corners[i:]+corners[:i]) for i in range(3));return k[0],role,corners

def architecture(a):
 tris=[];roles=[]
 for node in a.doc['nodes']:
  for p in a.doc['meshes'][node['mesh']]['primitives']:
   role=a.doc['materials'][p['material']]['name']
   if role not in previous.ARCH and not role.startswith('V13 Exterior '):continue
   vertices=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);tris.extend(vertices[ids]);roles.extend([role]*len(ids))
 return np.array(tris),roles

class ExteriorChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=Audit(OLD);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run();cls.old=previous.records(cls.a);cls.new=previous.records(cls.b);cls.new_materials={m['name']:m for m in cls.b.doc['materials'] if m['name'].startswith('V13 Exterior ')}
 def test_resource_geometry_counts_and_scene_exact(self):
  self.assertEqual(self.rb['errors'],[]);self.assertEqual(self.rb['statistics']['triangles'],35282);self.assertEqual(self.rb['statistics']['meshes'],71);self.assertEqual(self.rb['statistics']['degenerate_triangles'],0)
  for field in ('nodes','scenes','scene','extensionsUsed','extensionsRequired'):self.assertEqual(self.a.doc.get(field),self.b.doc.get(field))
 def test_all_old_resources_and_binary_prefix_unchanged(self):
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
  for field in ('materials','images','textures','samplers','accessors','bufferViews'):self.assertEqual(self.a.doc[field],self.b.doc[field][:len(self.a.doc[field])])
  for image in self.a.doc['images']:self.assertEqual(bytes(self.a.view(image['bufferView'])[0]),bytes(self.b.view(image['bufferView'])[0]))
 def test_entire_triangle_corner_multiset_exact_normalizing_only_new_UV1_and_material_role(self):
  actual=Counter()
  for key,count in self.new.items():actual[normalized(key)]+=count
  self.assertEqual(self.old,actual)
 def test_exact_exterior_selection_and_complete_original_inside_binding(self):
  expected=Counter({k:v for k,v in self.old.items() if selected_source(k)});actual=Counter()
  for key,count in self.new.items():
   if key[1].startswith('V13 Exterior '):actual[normalized(key)]+=count
  self.assertEqual(expected,actual)
  protected=Counter({k:v for k,v in self.old.items() if not selected_source(k)});remaining=Counter({k:v for k,v in self.new.items() if not k[1].startswith('V13 Exterior ')});self.assertEqual(protected,remaining)
 def test_exterior_categories_and_required_refined_binding(self):
  self.assertEqual(set(self.new_materials),{'V13 Exterior '+key for key in ROLES});counts=Counter()
  for key,count in self.new.items():
   if key[1].startswith('V13 Exterior '):counts[key[1][13:]]+=count
  self.assertEqual(dict(counts),EXPECTED)
 def test_materials_change_only_dedicated_base_colour_and_preserve_normal_roughness(self):
  old_by_name={m['name']:m for m in self.a.doc['materials']}
  for name,material in self.new_materials.items():
   role=name[13:];old=old_by_name[ROLES[role]];restored=copy.deepcopy(material);self.assertEqual(restored['pbrMetallicRoughness']['baseColorFactor'],[1,1,1,1]);self.assertEqual(restored['pbrMetallicRoughness']['baseColorTexture']['texCoord'],1);restored['name']=old['name'];restored['pbrMetallicRoughness']['baseColorTexture']=old['pbrMetallicRoughness']['baseColorTexture']
   if 'baseColorFactor' in old['pbrMetallicRoughness']:restored['pbrMetallicRoughness']['baseColorFactor']=old['pbrMetallicRoughness']['baseColorFactor']
   else:restored['pbrMetallicRoughness'].pop('baseColorFactor')
   self.assertEqual(restored,old)
 def test_UV1_follows_declared_world_coordinate_projection(self):
  for key in self.new:
   if not key[1].startswith('V13 Exterior '):continue
   role=key[1][13:];p=world(key);n=normal(key);horizontal=role in ('concrete_horizontal','concrete_soffit')
   if horizontal:expected=np.stack(((p[:,0]+7)/14,1-(p[:,1]+7)/14),axis=1)
   else:
    side=role in ('red_side','plaster_side') or (role=='plaster_plain' and p[:,0].min()>=6.49) or (role=='concrete_vertical' and abs(n[0])>abs(n[1]));u=p[:,1] if side else p[:,0];expected=np.stack(((u+7)/14,1-p[:,2]/6),axis=1)
   actual=np.array([dict(c)['TEXCOORD_1'] for c in key[2]]);self.assertTrue(np.allclose(expected,actual,rtol=0,atol=6e-8));self.assertTrue(((actual>=0)&(actual<=1)).all())
 def test_new_images_decode_and_clamped_sampler(self):
  import io
  self.assertEqual(len(self.b.doc['images'])-len(self.a.doc['images']),8)
  for name,mat in self.new_materials.items():
   texture=self.b.doc['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']];image=self.b.doc['images'][texture['source']];sampler=self.b.doc['samplers'][texture['sampler']];self.assertEqual((sampler['wrapS'],sampler['wrapT']),(33071,33071));data=bytes(self.b.view(image['bufferView'])[0])
   with Image.open(io.BytesIO(data)) as im:im.load();self.assertEqual(im.mode,'RGB');self.assertEqual(im.size,(16,16) if name.endswith('concrete_soffit') else (2048,1024))
 def test_inside_rays_hit_same_original_white_material(self):
  data=architecture(self.b);before=architecture(self.a)
  for x in (-5.5,-3,0,3,5.5):
   for depth in (-2,0,2):
    for direction in ((0,1,0),(0,-1,0)):
     a=previous.first_hit(before,[x,2.2,depth],direction);b=previous.first_hit(data,[x,2.2,depth],direction);self.assertEqual(a,b);self.assertEqual(b['role'],previous.WHITE)
  for x in (-5.5,-4.1,-.1,1.62,3.86,6.12):
   for height in (.5,1.12,3.75,4.10):
    a=previous.first_hit(before,[x,height,0],[0,0,1]);b=previous.first_hit(data,[x,height,0],[0,0,1]);self.assertEqual(a,b);self.assertEqual(b['role'],previous.WHITE)
 def test_original_glass_optics_sign_frames_pull_and_notices_exact(self):
  names={'Textured stained cast concrete','Textured weathered mineral plaster','Textured worn terracotta paint'};old=Counter({k:v for k,v in self.old.items() if k[1] not in names});new=Counter({k:v for k,v in self.new.items() if k[1] not in names and not k[1].startswith('V13 Exterior ')});self.assertEqual(old,new)
 def test_original_model_bytes_unchanged(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'8bed7ced3767fd22004318d6d37ad4edc07540f81d28b44c44aeb88d8ed1daf3')

if __name__=='__main__':
 destination=Path(os.environ.get('GROCERY_V13_REPORT',str(BASE/'preservation-b.json'))).resolve();destination.relative_to(BASE.resolve())
 if destination.exists():raise FileExistsError(destination)
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ExteriorChecks));report={'passed':result.wasSuccessful(),'tests':result.testsRun,'model':MODEL.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':ExteriorChecks.rb['statistics'],'selected_triangles':EXPECTED,'limits':'Exact geometry/corner preservation except new albedo UV1 on selected exterior users, exact protected interior bindings, finite material rays; no human appearance approval or Godot integration.'};destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
 if not result.wasSuccessful():raise SystemExit(1)
