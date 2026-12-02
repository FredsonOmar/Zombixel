"""Exact old-corner subtraction plus independent new-wire geometry checks."""
from pathlib import Path
from collections import Counter
import copy,hashlib,importlib.util,json,os,sys,unittest,math
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v16-grilles';OLD=ROOT/'output/soviet-grocery-store/v15-storefront/candidate-a/soviet_grocery_store_v15.glb';MODEL=Path(os.environ.get('GROCERY_V16_MODEL',str(BASE/'candidate-c/soviet_grocery_store_v16.glb')))
spec=importlib.util.spec_from_file_location('old_corner_observer',ROOT/'ferramentas/soviet_grocery_store/v12/verify.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
BAYS=[(-.52,1.53),(1.72,3.77),(3.96,6.01)]
def world(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,-1,1])
def chosen(k):
 if k[1]!='Worn steel rails and grille':return False
 p=world(v.position(k))
 return any(((p>=np.array([a+.057998,-3.537002,1.372998]))&(p<=np.array([b-.057998,-3.522998,3.467002]))).all() for a,b in BAYS)
def primitive_records(a,p):
 values={k:a.accessor(i)[1] for k,i in sorted(p['attributes'].items())};ids=np.array(a.accessor(p['indices'])[1],dtype=int).ravel();out=Counter()
 for j in range(0,len(ids),3):
  corners=[tuple((k,tuple(x[i])) for k,x in values.items()) for i in ids[j:j+3]];out[min(tuple(corners[i:]+corners[:i]) for i in range(3))]+=1
 return out
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.a=v.Audit(OLD);cls.b=v.Audit(MODEL);cls.a.run();cls.audit=cls.b.run();cls.old=v.records(cls.a);cls.oldlen=len(cls.a.doc['meshes'][9]['primitives']);cls.added=cls.b.doc['meshes'][9]['primitives'][cls.oldlen:]
 def test_required_three_new_grille_batches_RED_GREEN(self):self.assertEqual(len(self.added),3);self.assertFalse(self.audit['errors']);self.assertEqual(self.audit['statistics'],{'meshes':98,'primitives':128,'triangles':35150,'degenerate_triangles':0,'images':23})
 def test_exact_old_subtraction_only_12000_front_wire_triangles(self):
  before=self.a.doc['meshes'][9]['primitives'][0];after=self.b.doc['meshes'][9]['primitives'][0];expected=Counter({k[2]:n for k,n in self.old.items() if k[0]=='Grocery - Worn steel rails and grille' and not chosen(k)});self.assertEqual(primitive_records(self.b,after),expected);removed=Counter({k:n for k,n in self.old.items() if chosen(k)});self.assertEqual(sum(removed.values()),12000);self.assertEqual(sum(primitive_records(self.a,before).values())-sum(primitive_records(self.b,after).values()),12000)
 def test_other_geometry_and_all_resources_exact(self):
  restored=copy.deepcopy(self.b.doc);restored['meshes'][9]['primitives']=restored['meshes'][9]['primitives'][:self.oldlen];restored['meshes'][9]['primitives'][0]['indices']=self.a.doc['meshes'][9]['primitives'][0]['indices']
  for key in ('accessors','bufferViews'):restored[key]=restored[key][:len(self.a.doc[key])]
  restored['buffers']=self.a.doc['buffers'];self.assertEqual(restored,self.a.doc);self.assertTrue(self.b.buffers[0].startswith(self.a.buffers[0]))
 def test_new_wire_bounds_material_and_glass_clearance(self):
  self.assertEqual(len(self.added),3)
  for i,p in enumerate(self.added):
   self.assertEqual(self.b.doc['materials'][p['material']]['name'],'Worn steel rails and grille');pos=world(np.array(self.b.accessor(p['attributes']['POSITION'])[1]));a,b=BAYS[i];self.assertTrue(((pos>=[a+.0579,-3.58,1.3729])&(pos<=[b-.0579,-3.48,3.4671])).all());self.assertGreater((-3.415-pos[:,1]).min(),.06);self.assertEqual(len(self.b.accessor(p['indices'])[1]),12000)
 def test_new_shading_frames_unit_orthogonal_and_oriented(self):
  self.assertEqual(len(self.added),3)
  for p in self.added:
   pos=np.array(self.b.accessor(p['attributes']['POSITION'])[1]);normal=np.array(self.b.accessor(p['attributes']['NORMAL'])[1]);tangent=np.array(self.b.accessor(p['attributes']['TANGENT'])[1]);ids=np.array(self.b.accessor(p['indices'])[1],dtype=int).reshape(-1,3);self.assertTrue(np.allclose(np.linalg.norm(normal,axis=1),1,atol=2e-6,rtol=0));self.assertTrue(np.allclose(np.linalg.norm(tangent[:,:3],axis=1),1,atol=2e-6,rtol=0));self.assertLess(np.abs(np.einsum('ij,ij->i',normal,tangent[:,:3])).max(),2e-6);self.assertEqual(set(tangent[:,3]),{-1.,1.});tri=pos[ids];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);n/=np.linalg.norm(n,axis=1)[:,None];self.assertGreater(np.einsum('ij,ij->i',n,normal[ids].mean(1)).min(),.999)
 def test_each_rod_closed_positive_volume(self):
  self.assertEqual(len(self.added),3)
  for p in self.added:
   pos=np.array(self.b.accessor(p['attributes']['POSITION'])[1]);ids=np.array(self.b.accessor(p['indices'])[1],dtype=int).reshape(-1,3)
   for j in range(0,len(ids),20):
    triangles=pos[ids[j:j+20]];edges=Counter();volume=0.
    for t in triangles:
     volume+=float(t[0]@np.cross(t[1],t[2]))/6
     for a,b in ((0,1),(1,2),(2,0)):edges[(tuple(t[a]),tuple(t[b]))]+=1
    self.assertTrue(all(edges[(b,a)]==n for (a,b),n in edges.items()));self.assertGreater(volume,0)
 def test_fixed_nominal_path_endpoints_and_bounded_nonrepeated_curves(self):
  ledger_path=MODEL.parent/'paths.json';self.assertTrue(ledger_path.exists());ledger=json.loads(ledger_path.read_text());self.assertEqual(len(ledger),3);moved=0
  for i,entry in enumerate(ledger):
   a,b=BAYS[i];width=b-a-.13;total=0
   for chain in entry['chains']:
    slope=1.58*chain['slope_direction'];intercept=chain['line_index']*.37;ends=[]
    for u in (-width/2,width/2):
     z=slope*u+intercept
     if -1.04<=z<=1.04:ends.append((u,z))
    for z in (-1.04,1.04):
     u=(z-intercept)/slope
     if -width/2<u<width/2:ends.append((u,z))
    self.assertEqual(len(ends),2);p=np.array(chain['points_Zup']);start=np.array([(a+b)/2+ends[0][0],-3.53,2.42+ends[0][1]]);end=np.array([(a+b)/2+ends[1][0],-3.53,2.42+ends[1][1]]);self.assertTrue(np.allclose(p[0],start,rtol=0,atol=1e-12));self.assertTrue(np.allclose(p[-1],end,rtol=0,atol=1e-12));straight=np.linspace(start,end,len(p));delta=np.linalg.norm(p-straight,axis=1);self.assertLessEqual(delta.max(),.055001);moved+=int((delta>.015).sum());total+=len(p)-1
   self.assertEqual(total,200)
  self.assertGreater(moved,25)
 def test_baseline_preserved(self):self.assertEqual(hashlib.sha256(OLD.read_bytes()).hexdigest(),'f446e205c940592c9d710f6d56fd358bfe0585e4fab90a72f86d2644121d3771')
if __name__=='__main__':
 out=Path(os.environ.get('GROCERY_V16_REPORT',str(BASE/'preservation-c.json')))
 if out.exists():raise FileExistsError(out)
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks));out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps({'passed':r.wasSuccessful(),'tests':r.testsRun,'sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'statistics':Checks.audit['statistics'],'removed_triangles':12000,'added_triangles':12000,'wire_segments':600,'limits':'Fixed nominal endpoint and finite rod geometry/shading checks, no engineering or exact photographed bend reconstruction.'},indent=2)+'\n');sys.exit(0 if r.wasSuccessful() else 1)
