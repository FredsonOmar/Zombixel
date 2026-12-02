"""Independent finite seam/coverage checks plus exact protected corner/resources."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,os,sys,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v18-corner';OLD=ROOT/'output/soviet-grocery-store/v17-concrete/candidate-c/soviet_grocery_store_v17.glb';MODEL=Path(os.environ.get('GROCERY_V18_MODEL',str(BASE/'candidate-e/soviet_grocery_store_v18.glb')))
s=importlib.util.spec_from_file_location('frozen_corner_reader',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def world(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,-1,1])
def kind(k):
 p=world(r.position(k));lo=p.min(0);hi=p.max(0);n=np.cross(p[1]-p[0],p[2]-p[0]);n/=np.linalg.norm(n)
 if n[0]>=-.01:return None
 if k[1]=='V13 Exterior concrete_vertical' and (lo>=[-6.570002,-3.550002,4.349998]).all() and (hi<=[-6.557998,-3.259998,4.440002]).all():return 'coping'
 if not((lo>=[-6.500002,-3.545002,.339]).all() and (hi<=[-6.491998,-3.279998,4.351]).all()):return None
 if k[1] in ('V13 Exterior plaster_front','V13 Exterior plaster_side') and lo[1]>=-3.520002:return 'plaster'
 if k[1] in ('V13 Exterior red_front','V13 Exterior red_side') and hi[1]<=-3.304998:return 'red'
 return None
CUT={k:float(np.float32(v)) for k,v in {'plaster':-3.392000198364258,'red':-3.4,'coping':-3.4780001640319824}.items()}
def inverse_red(p):
 p=p.copy();inner=float(np.float32(-6.492));outer=float(np.float32(-6.515));oldouter=float(np.float32(-6.5));p[:,0]=inner+(p[:,0]-inner)*(oldouter-inner)/(outer-inner);return p

def sampled_hits(counter,y,z):
 # x-axis ray is independent of exporter and producer; count nearest surfaces.
 triangles=[]
 for k,n in counter.items():
  if k[1].startswith('V13 Exterior ') or k[1].startswith('V17 Concrete ') or k[1]=='Textured weathered mineral plaster':triangles.extend([world(r.position(k))]*n)
 tri=np.array(triangles);o=np.array([-8.,y,z]);d=np.array([1.,0,0]);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];pv=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,pv);ok=np.abs(det)>1e-10;iv=np.zeros(len(det));iv[ok]=1/det[ok];tv=o-tri[:,0];u=np.einsum('ij,ij->i',tv,pv)*iv;q=np.cross(tv,e1);v=(q@d)*iv;t=np.einsum('ij,ij->i',e2,q)*iv;ix=np.where(ok&(u>1e-8)&(v>1e-8)&(u+v<1-1e-8)&(t>1e-7))[0]
 if not len(ix):return None,0
 nearest=t[ix].min();return float(o[0]+nearest),int((np.abs(t[ix]-nearest)<2e-6).sum())

class JointChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=r.Audit(OLD);cls.b=r.Audit(MODEL);cls.a.run();cls.report=cls.b.run();cls.old=r.records(cls.a);cls.new=r.records(cls.b);cls.selected=Counter({k:n for k,n in cls.old.items() if kind(k) is not None});cls.protected=cls.old-cls.selected;cls.outputs=cls.new-cls.protected
 def test_single_exterior_surface_RED_GREEN(self):
  for y in (-3.3731,-3.3457,-3.3023):
   for z in (1.613,2.437,3.853):
    x,count=sampled_hits(self.new,y,z);self.assertIsNotNone(x);self.assertAlmostEqual(x,-6.5,delta=2e-6);self.assertEqual(count,1,(y,z,count))
  for y in (-3.4513,-3.3917,-3.3331):
   x,count=sampled_hits(self.new,y,4.3917);self.assertAlmostEqual(x,float(np.float32(-6.57)),delta=2e-6);self.assertEqual(count,1,(y,count))
 def test_red_corner_reaches_existing_outer_coating_plane(self):
  for y in (-3.5037,-3.4511,-3.4137,-3.3773):
   for z in (.5337,.8741,1.1537):
    x,count=sampled_hits(self.new,y,z);self.assertAlmostEqual(x,float(np.float32(-6.515)),delta=2e-6);self.assertEqual(count,1)
 def test_actual_resources_counts_and_scene(self):
  self.assertFalse(self.report['errors']);self.assertEqual(self.report['statistics'],{'meshes':98,'primitives':139,'triangles':35119,'degenerate_triangles':0,'images':27})
  for field in ('nodes','scenes','scene','asset','materials','images','textures','samplers','extensionsUsed','extensionsRequired'):self.assertEqual(self.a.doc.get(field),self.b.doc.get(field))
  for field in ('accessors','bufferViews'):self.assertEqual(self.a.doc[field],self.b.doc[field][:len(self.a.doc[field])])
  self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
 def test_all_protected_corners_and_materials_exact(self):
  self.assertFalse(self.protected-self.new);self.assertEqual(sum(self.selected.values()),142);self.assertEqual(sum(self.outputs.values()),111)
  for k,n in self.outputs.items():
   p=world(r.position(k));self.assertTrue(((p>=[-6.571,-3.551,.339])&(p<=[-6.491,-3.259,4.441])).all());self.assertIn(k[1],{k[1] for k in self.selected})
  for i,m in enumerate(self.a.doc['meshes']):
   if i not in (4,5,6):self.assertEqual(m,self.b.doc['meshes'][i])
 def test_every_new_triangle_within_one_declared_clipped_source_with_UV_preserved(self):
  for k in self.outputs:
   p=world(r.position(k));red=k[1].startswith('V13 Exterior red_');q=inverse_red(p) if red else p;matched=False
   for src in self.selected:
    if src[0]!=k[0] or src[1]!=k[1]:continue
    source=world(r.position(src));e1=source[1]-source[0];e2=source[2]-source[0];normal=np.cross(e1,e2);normal/=np.linalg.norm(normal);tv=q-source[0]
    if np.abs(tv@normal).max()>2e-6:continue
    gram=np.array([[e1@e1,e1@e2],[e1@e2,e2@e2]]);bary=np.linalg.solve(gram,np.stack((tv@e1,tv@e2))).T;weights=np.column_stack((1-bary.sum(1),bary))
    if weights.min()<-.002 or weights.max()>1.002 or q[:,1].max()>CUT[kind(src)]+2e-6:continue
    attrs=('TEXCOORD_0','TEXCOORD_1')
    if all(np.allclose(weights@np.array([dict(c)[a] for c in src[2]]),np.array([dict(c)[a] for c in k[2]]),atol=2e-5,rtol=0) for a in attrs):matched=True;break
   self.assertTrue(matched,'New triangle outside independently clipped source or changed interpolated attributes')
 def test_new_shading_frames_orientation(self):
  for k in self.outputs:
   pos=r.position(k);n=np.cross(pos[1]-pos[0],pos[2]-pos[0]);n/=np.linalg.norm(n)
   for c in k[2]:
    a=dict(c);normal=np.array(a['NORMAL']);t=np.array(a['TANGENT']);self.assertAlmostEqual(np.linalg.norm(normal),1,delta=2e-6);self.assertAlmostEqual(np.linalg.norm(t[:3]),1,delta=2e-6);self.assertLess(abs(normal@t[:3]),2e-6);self.assertGreater(normal@n,.99999);self.assertIn(t[3],(-1.,1.))
 def test_no_missing_or_duplicate_clipped_surface_area(self):
  # Independent 2D source-domain clipping/integration. Absolute 2e-8 m² and
  # relative .002 budgets account for FLOAT rounding on tiny bevel triangles.
  for src,multiplicity in self.selected.items():
   source=world(r.position(src));e1=source[1]-source[0];e2=source[2]-source[0];normal=np.cross(e1,e2);length=np.linalg.norm(normal);normal/=length;gram=np.array([[e1@e1,e1@e2],[e1@e2,e2@e2]])
   polygon=[np.array([0.,0.]),np.array([1.,0.]),np.array([0.,1.])];cut=CUT[kind(src)];expected=[]
   for prev,cur in zip(polygon[-1:]+polygon[:-1],polygon):
    pd=cut-(source[0]+prev[0]*e1+prev[1]*e2)[1];cd=cut-(source[0]+cur[0]*e1+cur[1]*e2)[1]
    if (pd>=0)!=(cd>=0):expected.append(prev+pd/(pd-cd)*(cur-prev))
    if cd>=0:expected.append(cur)
   target=r.overlap_unit_triangle(expected)*multiplicity;coverage=0.
   for k,n in self.outputs.items():
    if k[:2]!=src[:2]:continue
    p=world(r.position(k));p=inverse_red(p) if kind(src)=='red' else p;tv=p-source[0]
    if np.abs(tv@normal).max()>2e-6:continue
    cross=np.cross(p[1]-p[0],p[2]-p[0])
    if cross@normal<=0:continue
    bary=np.linalg.solve(gram,np.stack((tv@e1,tv@e2))).T;coverage+=r.overlap_unit_triangle(list(bary))*n
   self.assertAlmostEqual(coverage*length,target*length,delta=max(2e-8,target*length*.002))
 def test_original_model_preserved(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'2f5e774d27b32f57e1bc93776deb12fcae89bce204b51ca8180c40678d25db2f')
if __name__=='__main__':
 out=Path(os.environ.get('GROCERY_V18_REPORT',str(BASE/'preservation-final-e.json'))).resolve();out.relative_to(BASE.resolve())
 if out.exists():raise FileExistsError(out)
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(JointChecks));out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'passed':result.wasSuccessful(),'tests':result.testsRun,'model':MODEL.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':JointChecks.report['statistics'],'selected_source_triangles':142,'selected_output_triangles':111,'scope':'Independent clipping/coverage and sampled unique exterior hits; exact unrelated attributes/resources. Finite checks are not full-building engineering or visual acceptance.'},indent=2)+'\n');sys.exit(0 if result.wasSuccessful() else 1)
