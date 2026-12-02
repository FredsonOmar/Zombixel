"""Independent rigid-translation, mounting-face and exact byte preservation QA."""
from pathlib import Path
import copy,hashlib,json,os,struct,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v10-pull-metal'
SOURCE=ROOT/'output/soviet-grocery-store/v9-glass/candidate/soviet_grocery_store_v9.glb'
MODEL=Path(os.environ.get('GROCERY_V10_MODEL',str(BASE/'candidate/soviet_grocery_store_v10.glb')))
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
TARGETS=['V8 Entrance left vertical pull','V8 Entrance pull mounting 0','V8 Entrance pull mounting 1']
FRAME='V8 Entrance leaf raised vertical 0'

def primitives(a,name):
 node=next(n for n in a.doc['nodes'] if n['name']==name);return a.doc['meshes'][node['mesh']]['primitives']
def points(a,name):return np.concatenate([np.array(a.accessor(p['attributes']['POSITION'])[1]) for p in primitives(a,name)])
def slot(a,name):
 p=primitives(a,name);assert len(p)==1;return p[0]['attributes']['POSITION']

class MountChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=Audit(SOURCE);cls.b=Audit(MODEL);cls.ra=cls.a.run();cls.rb=cls.b.run();cls.ids=[slot(cls.a,n) for n in TARGETS]
 def test_resource_audit(self):self.assertEqual(self.rb['errors'],[]);self.assertEqual(self.ra['statistics'],self.rb['statistics'])
 def test_only_three_position_accessor_bounds_changed_in_JSON(self):
  doc=copy.deepcopy(self.b.doc)
  for idx in self.ids:
   for field in ('min','max'):doc['accessors'][idx][field]=self.a.doc['accessors'][idx][field]
  self.assertEqual(doc,self.a.doc)
 def test_only_position_X_byte_slots_changed_in_BIN(self):
  old=bytearray(self.a.buffers[0]);new=bytearray(self.b.buffers[0])
  for idx in self.ids:
   ac=self.a.doc['accessors'][idx];view=self.a.doc['bufferViews'][ac['bufferView']];offset=view.get('byteOffset',0)+ac.get('byteOffset',0);stride=view.get('byteStride',12)
   for i in range(ac['count']):at=offset+i*stride;new[at:at+4]=old[at:at+4]
  self.assertEqual(new,old)
 def test_exact_translation_with_every_other_channel_unchanged(self):
  dx=-3.335-(-3.25)
  for name in TARGETS:
   a=points(self.a,name);b=points(self.b,name);expected=a.copy();expected[:,0]=np.array([struct.unpack('<f',struct.pack('<f',x+dx))[0] for x in a[:,0]])
   np.testing.assert_array_equal(b,expected)
   self.assertEqual(primitives(self.a,name),primitives(self.b,name))
 def test_baseline_RED_mount_over_glass_candidate_GREEN_on_metal_width(self):
  frame=points(self.a,FRAME);xmin,xmax=frame[:,0].min(),frame[:,0].max()
  self.assertTrue(all(points(self.a,n)[:,0].min()>xmax for n in TARGETS))
  for name in TARGETS:
   p=points(self.b,name);self.assertGreaterEqual(p[:,0].min(),xmin);self.assertLessEqual(p[:,0].max(),xmax)
 def test_mounts_enter_actual_stile_front_and_stay_ahead_of_glass(self):
  frame=points(self.b,FRAME);front=frame[:,2].max();rear=frame[:,2].min()
  for name in TARGETS[1:]:
   p=points(self.b,name);self.assertLess(p[:,2].min(),front);self.assertGreater(p[:,2].min(),rear);self.assertGreater(p[:,2].max(),front)
   self.assertGreater(p[:,1].min(),frame[:,1].min());self.assertLess(p[:,1].max(),frame[:,1].max())
   # All attachment vertices are exterior to the optical pane plane at Z=3.315.
   self.assertGreater(p[:,2].min(),3.315)
 def test_actual_stile_face_ray_at_each_attachment_center(self):
  ps=primitives(self.b,FRAME);tri=[]
  for p in ps:
   v=np.array(self.b.accessor(p['attributes']['POSITION'])[1]);ids=np.array(self.b.accessor(p['indices'])[1],dtype=int).reshape(-1,3);tri.extend(v[ids])
  tri=np.array(tri)
  for name in TARGETS[1:]:
   p=points(self.b,name);center=(p.min(0)+p.max(0))/2;o=np.array([center[0],center[1],3.50]);d=np.array([0.,0.,-1.]);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];pv=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,pv);ok=np.abs(det)>1e-10;inv=np.zeros(len(det));inv[ok]=1/det[ok];t=o-tri[:,0];u=np.einsum('ij,ij->i',t,pv)*inv;q=np.cross(t,e1);v=(q@d)*inv;dist=np.einsum('ij,ij->i',e2,q)*inv;hits=dist[ok&(u>=0)&(v>=0)&(u+v<=1)&(dist>0)]
   self.assertTrue(len(hits)>0);hit=3.50-hits.min();self.assertAlmostEqual(float(hit),3.402,delta=1e-6);self.assertLess(p[:,2].min(),hit)
 def test_pull_mount_contacts_and_height_depth_preserved(self):
  bar=points(self.b,TARGETS[0])
  for name in TARGETS[1:]:
   p=points(self.b,name);self.assertLess(p[:,2].min(),bar[:,2].max());self.assertGreater(p[:,2].max(),bar[:,2].min());self.assertGreater(p[:,1].min(),bar[:,1].min());self.assertLess(p[:,1].max(),bar[:,1].max())
  for name in TARGETS:np.testing.assert_array_equal(points(self.a,name)[:,1:],points(self.b,name)[:,1:])
 def test_functional_glass_and_approved_sign_preserved(self):
  self.assertEqual(self.a.doc['materials'],self.b.doc['materials']);self.assertEqual(self.a.doc['images'],self.b.doc['images'])
  glass=next(m for m in self.b.doc['materials'] if m['name']=='V9 Entrance clear optical glass');self.assertEqual(glass['extensions']['KHR_materials_transmission']['transmissionFactor'],1)
  self.assertFalse(any('backing' in n['name'].lower() and n['name'].startswith('V8 Entrance') for n in self.b.doc['nodes']))
 def test_baseline_exact_hash(self):self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'7a0ac68897687e9b4cf044ef55ba8d4f06a1b383a0196bd3ceceecdc1f1c363f')

if __name__=='__main__':
 dest=BASE/'preservation.json'
 if dest.exists():raise FileExistsError(dest)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(MountChecks))
 doc={'tests':r.testsRun,'passed':r.wasSuccessful(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':MountChecks.rb['statistics'],'moved_nodes':TARGETS,'mounting':'Both mounting cylinders overlap actual metal stile face and remain exterior to glass; finite ray samples, not mechanical certification.'}
 dest.write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8');print(json.dumps(doc))
 if not r.wasSuccessful():raise SystemExit(1)
