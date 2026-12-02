"""Independent current-corner/material preservation and exact visible concrete scope."""
from pathlib import Path
from collections import Counter
import copy,hashlib,importlib.util,io,json,os,sys,unittest
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v17-concrete';OLD=ROOT/'output/soviet-grocery-store/v16-grilles/candidate-c/soviet_grocery_store_v16.glb';MODEL=Path(os.environ.get('GROCERY_V17_MODEL',str(BASE/'candidate-c/soviet_grocery_store_v17.glb')))
spec=importlib.util.spec_from_file_location('immutable_corner_reader',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
EXPECTED={'horizontal_trim':95,'horizontal_stairs':75,'vertical_front':247,'vertical_side':240}
SOURCE={'horizontal_trim':'V13 Exterior concrete_horizontal','horizontal_stairs':'V13 Exterior concrete_horizontal','vertical_front':'V13 Exterior concrete_vertical','vertical_side':'V13 Exterior concrete_vertical'}
def expected_region(k):
 if k[1] not in set(SOURCE.values()):return None
 p=reader.position(k)[:,[0,2,1]]*np.array([1,-1,1]);c=p.mean(0);n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
 if c[2]>=4.1:return None
 is_step=all([c[0]>=-4.60,c[0]<=-.80,c[1]>=-5.5,c[1]<=-3.27,c[2]>=-.01,c[2]<=.72])
 if k[1]=='V13 Exterior concrete_horizontal':
  if n[2]<=.65 or not(is_step or c[1]<-3.33 or c[0]<-6.49):return None
  return 'horizontal_stairs' if is_step else 'horizontal_trim'
 if not(is_step or (c[1]<-3.33 and n[1]<-.01) or (c[0]<-6.49 and n[0]<-.01)):return None
 return 'vertical_side' if abs(n[0])>abs(n[1]) else 'vertical_front'
def restored(k):
 if not k[1].startswith('V17 Concrete '):return k
 role=k[1][13:];return k[0],SOURCE[role],k[2]
class ConcreteChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=reader.Audit(OLD);cls.b=reader.Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run();cls.old=reader.records(cls.a);cls.new=reader.records(cls.b)
 def test_required_concrete_revision_RED_GREEN(self):
  names={m['name'] for m in self.b.doc['materials']};self.assertTrue({'V17 Concrete '+x for x in EXPECTED}.issubset(names))
 def test_counts_and_no_errors(self):
  self.assertEqual(self.rb['errors'],[]);self.assertEqual(self.rb['statistics'],{'meshes':98,'primitives':134,'triangles':35150,'degenerate_triangles':0,'images':27})
 def test_entire_corner_multiset_exact_except_selected_colour_roles(self):
  actual=Counter()
  for k,n in self.new.items():actual[restored(k)]+=n
  self.assertEqual(actual,self.old)
 def test_exact_scope_and_protected_bindings(self):
  expected=Counter();actual=Counter();counts=Counter()
  for k,n in self.old.items():
   role=expected_region(k)
   if role is not None:expected[(k,role)]+=n
  for k,n in self.new.items():
   if k[1].startswith('V17 Concrete '):role=k[1][13:];actual[(restored(k),role)]+=n;counts[role]+=n
  self.assertEqual(counts,EXPECTED);self.assertEqual(actual,expected)
  protected=Counter({k:n for k,n in self.old.items() if expected_region(k) is None});remaining=Counter({k:n for k,n in self.new.items() if not k[1].startswith('V17 Concrete ')});self.assertEqual(protected,remaining)
 def test_old_resources_and_scene_exact(self):
  for field in ('nodes','scenes','scene','extensionsUsed','extensionsRequired','samplers'):self.assertEqual(self.a.doc.get(field),self.b.doc.get(field))
  for field in ('materials','images','textures','accessors','bufferViews'):self.assertEqual(self.a.doc[field],self.b.doc[field][:len(self.a.doc[field])])
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
 def test_clones_change_only_name_and_base_colour_image(self):
  old={m['name']:m for m in self.a.doc['materials']};new=[m for m in self.b.doc['materials'] if m['name'].startswith('V17 Concrete ')];self.assertEqual(len(new),4)
  for m in new:
   source=old[SOURCE[m['name'][13:]]];q=copy.deepcopy(m);q['name']=source['name'];q['pbrMetallicRoughness']['baseColorTexture']['index']=source['pbrMetallicRoughness']['baseColorTexture']['index'];self.assertEqual(q,source)
 def test_four_new_images_decode_sampler_and_real_colour_change(self):
  self.assertEqual(len(self.b.doc['images'])-len(self.a.doc['images']),4)
  for m in self.b.doc['materials']:
   if not m['name'].startswith('V17 Concrete '):continue
   texture=self.b.doc['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']];im=self.b.doc['images'][texture['source']];data=bytes(self.b.view(im['bufferView'])[0]);sampler=self.b.doc['samplers'][texture['sampler']];self.assertEqual((sampler['wrapS'],sampler['wrapT']),(33071,33071));self.assertEqual(m['pbrMetallicRoughness']['baseColorTexture']['texCoord'],1)
   with Image.open(io.BytesIO(data)) as image:image.load();self.assertEqual(image.mode,'RGB');self.assertEqual(image.size,(2048,1024));self.assertGreater(np.asarray(image).std(),2)
 def test_only_concrete_mesh_grouping_changed(self):
  for i,m in enumerate(self.a.doc['meshes']):
   if i!=4:self.assertEqual(m,self.b.doc['meshes'][i])
  for p in self.b.doc['meshes'][4]['primitives']:
   self.assertIn(p['attributes'],[p['attributes'] for p in self.a.doc['meshes'][4]['primitives']])
 def test_baseline_bytes_preserved(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'b9d8f58ad7c0e8d08e85a8c8b9be571ae4bf29832b9b4b5a294b1b735e474259')
if __name__=='__main__':
 out=Path(os.environ.get('GROCERY_V17_REPORT',str(BASE/'preservation-c.json'))).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ConcreteChecks));out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'passed':r.wasSuccessful(),'tests':r.testsRun,'model':MODEL.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':ConcreteChecks.rb['statistics'],'selected_triangles':EXPECTED,'scope':'Colour bindings only, exact all-corner comparison; finite material mask is not photo fidelity or native gameplay integration.'},indent=2)+'\n');sys.exit(0 if r.wasSuccessful() else 1)
