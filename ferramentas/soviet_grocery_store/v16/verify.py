"""Independent attribute/boundary preservation for local front-grille edits."""
from pathlib import Path
import copy,hashlib,json,os,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v16-grilles';OLD=ROOT/'output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.glb';MODEL=Path(os.environ.get('GROCERY_V16_MODEL',str(BASE/'candidate-a/soviet_grocery_store_v16.glb')));sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit
BAYS=[(-.52,1.53),(1.72,3.77),(3.96,6.01)]
def world(p):return np.asarray(p)[:,[0,2,1]]*np.array([1,-1,1])
def choose(role,p):
 if role!='Worn steel rails and grille':return None
 for i,(a,b) in enumerate(BAYS):
  if ((p>=np.array([a+.057998,-3.537002,1.372998]))&(p<=np.array([b-.057998,-3.522998,3.467002]))).all():return i
 return None
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=Audit(OLD);cls.b=Audit(MODEL);cls.a.run();cls.audit=cls.b.run();cls.changed=[]
  for mi,mesh in enumerate(cls.a.doc['meshes']):
   for pi,p in enumerate(mesh['primitives']):
    q=cls.b.doc['meshes'][mi]['primitives'][pi]
    if p['attributes']!=q['attributes']:cls.changed.append((mi,pi))
 def test_required_grille_change_RED_GREEN(self):self.assertEqual(self.changed,[(9,0)]);self.assertFalse(self.audit['errors']);self.assertEqual(self.audit['statistics'],{'meshes':98,'primitives':125,'triangles':35150,'degenerate_triangles':0,'images':23})
 def test_only_declared_primitive_attribute_references_changed_in_json(self):
  restored=copy.deepcopy(self.b.doc)
  for mi,pi in self.changed:
   p=self.a.doc['meshes'][mi]['primitives'][pi];q=restored['meshes'][mi]['primitives'][pi];self.assertEqual(p['indices'],q['indices']);self.assertEqual(p['material'],q['material']);self.assertEqual(p['attributes']['TEXCOORD_0'],q['attributes']['TEXCOORD_0']);q['attributes']=p['attributes']
  for key in ('accessors','bufferViews'):restored[key]=restored[key][:len(self.a.doc[key])]
  restored['buffers']=self.a.doc['buffers'];self.assertEqual(restored,self.a.doc);self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
 def test_selected_front_wires_only_nonselected_positions_normals_tangents_exact(self):
  p=self.a.doc['meshes'][9]['primitives'][0];q=self.b.doc['meshes'][9]['primitives'][0];v=np.array(self.a.accessor(p['attributes']['POSITION'])[1]);w=world(v);ids=np.array(self.a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);groups={};counts=[0,0,0]
  for t in ids:
   i=choose('Worn steel rails and grille',w[t])
   if i is not None:groups.setdefault(i,set()).update(t.tolist());counts[i]+=1
  self.assertEqual(counts,[4000,4000,4000]);selected=set().union(*groups.values());mask=np.array([i not in selected for i in range(len(v))]);self.assertTrue(mask.any())
  for field in ('POSITION','NORMAL','TANGENT'):
   a=np.array(self.a.accessor(p['attributes'][field])[1]);b=np.array(self.b.accessor(q['attributes'][field])[1]);self.assertTrue(np.array_equal(a[mask],b[mask]),field)
  delta=world(np.array(self.b.accessor(q['attributes']['POSITION'])[1]))-w;length=np.linalg.norm(delta,axis=1);self.assertGreater(length.max(),.02);self.assertLessEqual(length.max(),.055);self.assertTrue((length[mask]==0).all())
  means=[]
  for i,indices in groups.items():
   ix=np.array(sorted(indices));a,b=BAYS[i];u=(w[ix,0]-a-.065)/(b-a-.13);z=(w[ix,2]-1.38)/2.08;rim=(u<.004)|(u>.996)|(z<.004)|(z>.996);self.assertLess(length[ix][rim].max(),.00003);means.append(delta[ix].mean(0))
  self.assertGreater(np.ptp(np.array(means)[:,0]),.001)
 def test_unit_normal_tangent_and_winding_after_deformation(self):
  p=self.b.doc['meshes'][9]['primitives'][0];pos=np.array(self.b.accessor(p['attributes']['POSITION'])[1]);n=np.array(self.b.accessor(p['attributes']['NORMAL'])[1]);t=np.array(self.b.accessor(p['attributes']['TANGENT'])[1]);ids=np.array(self.b.accessor(p['indices'])[1],dtype=int).reshape(-1,3);self.assertTrue(np.allclose(np.linalg.norm(n,axis=1),1,rtol=0,atol=2e-5));self.assertTrue(np.allclose(np.linalg.norm(t[:,:3],axis=1),1,rtol=0,atol=2e-5));self.assertLess(np.abs(np.einsum('ij,ij->i',n,t[:,:3])).max(),2e-5)
  tri=pos[ids];geo=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);geo/=np.linalg.norm(geo,axis=1)[:,None];dots=np.einsum('ij,ij->i',geo,n[ids].mean(1));self.assertGreater(dots.min(),.4)
  oldp=self.a.doc['meshes'][9]['primitives'][0];oldt=np.array(self.a.accessor(oldp['attributes']['TANGENT'])[1]);self.assertTrue(np.array_equal(t[:,3],oldt[:,3]))
 def test_every_other_primitive_geometry_channel_and_material_exact(self):
  for mi,mesh in enumerate(self.a.doc['meshes']):
   for pi,p in enumerate(mesh['primitives']):
    if (mi,pi)==(9,0):continue
    self.assertEqual(p,self.b.doc['meshes'][mi]['primitives'][pi])
  for key in ('materials','images','textures','samplers','nodes','scenes'):self.assertEqual(self.a.doc[key],self.b.doc[key])
 def test_baseline_preserved(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'f446e205c940592c9d710f6d56fd358bfe0585e4fab90a72f86d2644121d3771')
if __name__=='__main__':
 out=Path(os.environ.get('GROCERY_V16_REPORT',str(BASE/'preservation.json')))
 if out.exists():raise FileExistsError(out)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks));out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'passed':r.wasSuccessful(),'tests':r.testsRun,'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':Checks.audit['statistics'],'changed_primitives':Checks.changed,'selected_front_grille_triangles':12000,'limits':'Bounded artistic displacement with topology/corner-channel preservation elsewhere; not mechanically reconstructed bends or structural validity.'},indent=2)+'\n');sys.exit(0 if r.wasSuccessful() else 1)
