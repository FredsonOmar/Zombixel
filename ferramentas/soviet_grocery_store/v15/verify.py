"""Independent full-corner preservation and bounded bead/contact checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,importlib.util,json,os,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v15-storefront';OLD=ROOT/'output/soviet-grocery-store/v14-no-conduit-lamp/candidate/soviet_grocery_store_v14.glb';MODEL=Path(os.environ.get('GROCERY_V15_MODEL',str(BASE/'candidate-a/soviet_grocery_store_v15.glb')))
spec=importlib.util.spec_from_file_location('exact_corner_observer',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
FRAME='V15 Storefront retained main frame light gray';BAYS=[(-.52,1.53),(1.72,3.77),(3.96,6.01)]
def world(key):return v.position(key)[:,[0,2,1]]*np.array([1,-1,1])
def allowed_frame(key):
 if key[1]!='Dull charcoal painted metal':return False
 p=world(key)
 for a,b in BAYS:
  c=(a+b)/2
  boxes=[([x0,-3.57,1.33 if label!='center' else 1.34],[x1,-3.33,3.52 if label!='center' else 3.51]) for label,x0,x1 in [('left',a+.015,a+.065),('right',b-.065,b-.015),('center',c-.021,c+.021)]]+ [([a,-3.50,z0],[b,-3.43,z1]) for z0,z1 in ((1.305,1.355),(3.485,3.535))]
  if any(((p>=np.array(lo)-2e-6)&(p<=np.array(hi)+2e-6)).all() for lo,hi in boxes):return True
 return False
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=v.Audit(OLD);cls.b=v.Audit(MODEL);cls.a.run();cls.audit=cls.b.run();cls.old=v.records(cls.a);cls.new=v.records(cls.b);cls.added=Counter({k:n for k,n in cls.new.items() if k[0].startswith('V15')});cls.retained=Counter({k:n for k,n in cls.new.items() if not k[0].startswith('V15')})
 def test_resource_integrity_and_required_new_detail_RED_GREEN(self):
  self.assertFalse(self.audit['errors']);self.assertEqual(self.audit['statistics']['degenerate_triangles'],0);self.assertEqual(self.audit['statistics']['triangles'],35150);self.assertEqual(sum(self.added.values()),324);self.assertEqual(len({k[0] for k in self.added}),27)
 def test_every_old_corner_unchanged_except_exact_frame_material_reassignment(self):
  normalized=Counter()
  for k,n in self.retained.items():normalized[(k[0],'Dull charcoal painted metal' if k[1]==FRAME else k[1],k[2])]+=n
  self.assertEqual(normalized,self.old)
 def test_exact_1620_frame_triangles_and_unaffected_old_metal(self):
  expected=Counter({k:n for k,n in self.old.items() if allowed_frame(k)});actual=Counter()
  for k,n in self.retained.items():
   if k[1]==FRAME:actual[(k[0],'Dull charcoal painted metal',k[2])]+=n
  self.assertEqual(sum(expected.values()),1620);self.assertEqual(expected,actual)
 def test_old_materials_images_buffers_accessors_nodes_preserved(self):
  for field in ('materials','images','textures','samplers','accessors','bufferViews','nodes'):self.assertEqual(self.a.doc[field],self.b.doc[field][:len(self.a.doc[field])])
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]));self.assertEqual(self.a.doc.get('extensionsUsed'),self.b.doc.get('extensionsUsed'));self.assertEqual(self.audit['statistics']['images'],23)
 def test_main_frame_new_material_only_declared_pbr_fields(self):
  new=next(m for m in self.b.doc['materials'] if m['name']==FRAME);old=self.a.doc['materials'][1];self.assertEqual(new['pbrMetallicRoughness'],{'baseColorFactor':[.29,.30,.26,1],'metallicFactor':.12,'roughnessFactor':.68});restored=copy.deepcopy(new);restored['name']=old['name'];restored['pbrMetallicRoughness']=old['pbrMetallicRoughness'];self.assertEqual(old,restored)
 def test_added_boxes_bounds_closedness_and_positive_volume(self):
  names={k[0] for k in self.added}
  for name in names:
   keys=[k for k in self.added if k[0]==name];self.assertEqual(sum(self.added[k] for k in keys),12);p=np.concatenate([world(k) for k in keys]);self.assertTrue(((p>=[-.472002,-3.578002,1.354998])&(p<=[5.962002,-3.409998,3.485002])).all());edges=Counter();volume=0.
   for k in keys:
    tri=v.position(k);volume+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
    for aa,bb in ((0,1),(1,2),(2,0)):edges[(tuple(tri[aa]),tuple(tri[bb]))]+=self.added[k]
   self.assertTrue(all(edges[(b,a)]==n for (a,b),n in edges.items()));self.assertGreater(volume,0)
 def test_all_new_parts_attached_to_old_frame_or_touching_companion(self):
  groups={name:np.concatenate([world(k) for k in self.added if k[0]==name]) for name in {k[0] for k in self.added}}
  oldparts=[]
  for a,b in BAYS:
   c=(a+b)/2
   oldparts.extend([(np.array([x0,-3.57,z0]),np.array([x1,-3.33,z1])) for x0,x1,z0,z1 in ((a+.015,a+.065,1.33,3.52),(b-.065,b-.015,1.33,3.52),(c-.021,c+.021,1.34,3.51))]);oldparts.extend([(np.array([a,-3.50,z0]),np.array([b,-3.43,z1])) for z0,z1 in ((1.305,1.355),(3.485,3.535))])
  for name,p in groups.items():
   lo,hi=p.min(0),p.max(0);others=oldparts+[(q.min(0),q.max(0)) for n,q in groups.items() if n!=name];self.assertTrue(any((np.minimum(hi,b)-np.maximum(lo,a)>=-2e-6).all() for a,b in others),name)
 def test_original_glass_white_interior_sign_and_hardware_exact(self):
  old=Counter({k:n for k,n in self.old.items() if not allowed_frame(k)});new=Counter({k:n for k,n in self.retained.items() if k[1]!=FRAME});self.assertEqual(old,new)
 def test_baseline_bytes_unchanged(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'d189c96ead6ff0b51e164984f45a5ab7f00a82baa58ea6cd02ecddff676befeb')
if __name__=='__main__':
 out=Path(os.environ.get('GROCERY_V15_REPORT',str(BASE/'preservation.json')));out.resolve().relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks));out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'passed':r.wasSuccessful(),'tests':r.testsRun,'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':Checks.audit['statistics'],'added_triangles':sum(Checks.added.values()),'reassigned_frame_triangles':1620,'limits':'Finite box/contact checks and exact old-corner preservation; not measured profile section or physical operability.'},indent=2)+'\n');sys.exit(0 if r.wasSuccessful() else 1)
