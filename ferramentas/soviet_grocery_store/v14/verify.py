"""Independent exact-subtraction observer for the excluded side accessories."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp';OLD=ROOT/'output/soviet-grocery-store/v13-exterior-finish/candidate-b/soviet_grocery_store_v13.glb';MODEL=BASE/'candidate/soviet_grocery_store_v14.glb'
spec=importlib.util.spec_from_file_location('corner_observer',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=v.Audit(OLD);cls.b=v.Audit(MODEL);cls.a.run();cls.audit=cls.b.run();cls.before=v.records(cls.a);cls.after=v.records(cls.b);cls.removed=cls.before-cls.after
 def test_resource_integrity_and_triangle_delta(self):
  self.assertEqual(self.audit['errors'],[]);self.assertEqual(self.audit['statistics']['triangles'],34826);self.assertEqual(self.audit['statistics']['degenerate_triangles'],0);self.assertEqual(sum(self.removed.values()),456);self.assertFalse(self.after-self.before)
 def test_removed_only_inside_explicit_tube_and_lamp_envelopes(self):
  roles={}
  for key,count in self.removed.items():
   role=key[1];p=v.position(key)[:,[0,2,1]]*np.array([1,-1,1]);roles[role]=roles.get(role,0)+count
   if role=='Warm frosted lamp and strip':self.assertTrue(((p>=[-6.761,-.101,2.979])&(p<=[-6.559,.111,3.381])).all())
   else:
    self.assertEqual(role,'Dull charcoal painted metal');side=((p>=[-6.754,-.121,2.989])&(p<=[-6.509,.131,3.371])).all();tube=((p>=[-6.573,-3.563,3.337])&(p<=[-4.597,2.401,3.853])).all();self.assertTrue(side or tube)
  self.assertEqual(roles,{'Dull charcoal painted metal':232,'Warm frosted lamp and strip':224})
 def test_zero_target_triangles_after_and_red_before(self):
  def targets(counter):
   n=0
   for key,count in counter.items():
    p=v.position(key)[:,[0,2,1]]*np.array([1,-1,1])
    if key[1]=='Warm frosted lamp and strip' and ((p>=[-6.761,-.101,2.979])&(p<=[-6.559,.111,3.381])).all():n+=count
    if key[1]=='Dull charcoal painted metal' and ((p[:,0]>=-6.573)&(p[:,0]<=-6.547)&(p[:,2]>=3.337)&(p[:,2]<=3.363)&(p[:,1]>=-.001)&(p[:,1]<=2.401)).all():n+=count
   return n
  self.assertGreaterEqual(targets(self.before),224);self.assertEqual(targets(self.after),0)
 def test_only_two_index_bindings_changed_all_old_bytes_and_materials_exact(self):
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]));restored=copy.deepcopy(self.b.doc);changed=[]
  for mi,m in enumerate(self.a.doc['meshes']):
   for pi,p in enumerate(m['primitives']):
    q=restored['meshes'][mi]['primitives'][pi]
    if q['indices']!=p['indices']:changed.append((mi,pi));q['indices']=p['indices']
  self.assertEqual(len(changed),2)
  for field in ('accessors','bufferViews'):restored[field]=restored[field][:len(self.a.doc[field])]
  restored['buffers']=self.a.doc['buffers'];self.assertEqual(restored,self.a.doc)
 def test_v13_unchanged(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'6a52e5d09b69103787f4d944f735bd504acd562ae35fc133bc512d1bf8d50b50')
if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks));out=BASE/'preservation.json'
 if out.exists():raise FileExistsError(out)
 out.write_text(json.dumps({'passed':r.wasSuccessful(),'tests':r.testsRun,'removed_triangles':sum(Checks.removed.values()),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest()},indent=2)+'\n');sys.exit(0 if r.wasSuccessful() else 1)
