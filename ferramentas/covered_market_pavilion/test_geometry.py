"""Finite support/clearance samples on transformed glTF triangles; not physics."""
import importlib.util, sys, unittest
from collections import Counter
from pathlib import Path
import numpy as np
import audit_export as api
spec=importlib.util.spec_from_file_location('market_contacts',api.ROOT/'ferramentas/neighborhood_garage_row/test_roof_contacts.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);c.api=api.shared
MODEL=Path(sys.argv.pop(1)) if len(sys.argv)>1 and sys.argv[1].endswith('.glb') else api.MODEL
class Geometry(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.m=c.triangles(MODEL);cls.r=api.audit(MODEL)
 def hit(self,n,x,z):
  h=c.heights(self.m[n],x,z);self.assertTrue(h,(n,x,z));return h
 def test_integrity(self): self.assertTrue(self.r['passed'],self.r)
 def test_pillars(self):
  for i,x in enumerate((-3.5,0,3.5)):
   for j,y in enumerate((-2.1,2.1)):
    k=i*2+j;floor=self.hit('Floor',x,-y);foot=self.hit('Foot_%d'%k,x,-y);post=self.hit('Pillar_%d'%k,x,-y)
    self.assertAlmostEqual(max(floor),min(foot),places=5);self.assertAlmostEqual(max(foot),min(post),places=5)
 def test_stalls(self):
  for i,x in enumerate((-2.55,0,2.55)):
   for j,dx in enumerate((-.75,.75)):
    for k,y in enumerate((.45,1.55)):
     leg=self.hit('Stall_%d_leg_%d_%d'%(i,j,k),x+dx,-y);floor=self.hit('Floor',x+dx,-y)
     planks=[h for n in self.m if n.startswith('Stall_%d_plank_'%i) for h in c.heights(self.m[n],x+dx,-y)]
     self.assertTrue(planks);self.assertAlmostEqual(min(leg),max(floor),places=5);self.assertAlmostEqual(max(leg),min(planks),places=5)
 def test_rafters_roof(self):
  for i,x in enumerate((-3.5,0,3.5)):
   for j,sign in enumerate((-1,1)):
    for y in (0.5,1.0,1.8):
     r=self.hit('Roof solid',x,-sign*y);b=self.hit('Rafter_%d_%d'%(i,j),x,-sign*y)
     self.assertLessEqual(min(b),min(r)+.03);self.assertGreaterEqual(max(b),min(r)-.03)
 def test_gutters(self):
  for side,y in enumerate((-2.58,2.58)):
   gutter=self.hit('Gutter_%d'%side,3.9,-y);pipe=self.hit('Downpipe_%d'%side,3.9,-y)
   self.assertAlmostEqual(min(gutter),max(pipe),places=5)
 def test_roof_closed_outward_and_two_pitch_planes(self):
  roof=self.m['Roof solid'];edges=Counter();directed=Counter();volume=0
  for tri in roof:
   pts=[tuple(round(float(v),5) for v in p) for p in tri]
   for j in range(3):
    a,b=pts[j],pts[(j+1)%3];edges[tuple(sorted((a,b)))]+=1;directed[(a,b)]+=1
   volume+=float(np.dot(tri[0],np.cross(tri[1],tri[2])))/6
  self.assertTrue(all(count==2 for count in edges.values()))
  self.assertTrue(all(count==directed[(b,a)] for (a,b),count in directed.items()))
  self.assertGreater(volume,1)
  for y in (-1.7,-.7,.7,1.7):
   heights=self.hit('Roof solid',.3,-y)
   self.assertAlmostEqual(max(heights)-min(heights),.16,places=5)
  self.assertGreater(max(self.hit('Roof solid',.3,0)),max(self.hit('Roof solid',.3,2)))
 def test_roof_seams_present_on_both_slopes(self):
  for side in range(2):
   self.assertEqual(len([n for n in self.m if n.startswith('RoofSeam_%d_'%side)]),7)
 def test_real_material_maps_and_hashes(self):
  import json,hashlib
  metadata=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'))
  self.assertEqual(len(metadata['sources']),6)
  for source in metadata['sources']:
   self.assertEqual(hashlib.sha256((api.ROOT/source['path']).read_bytes()).hexdigest(),source['sha256'])
  self.assertEqual(self.r['glb']['statistics']['images'],6)
  a=api.shared.load('market_maps',api.ROOT/'ferramentas/fuel_station/validate.py').Audit(MODEL);self.assertEqual(a.run()['errors'],[])
  for name in ('Concrete','Timber'):
   mat=next(m for m in a.doc['materials'] if m['name']==name)
   self.assertIn('baseColorTexture',mat['pbrMetallicRoughness']);self.assertIn('normalTexture',mat)
   self.assertIn('metallicRoughnessTexture',mat['pbrMetallicRoughness'])
 def test_aisle_samples(self):
  # 45 vertical rays, floor to head height; roof intentionally excluded.
  for x in np.linspace(-3.3,3.3,9):
   for y in np.linspace(-1.65,-.45,5):
    for name,faces in self.m.items():
     if name=='Floor': continue
     h=c.heights(faces,float(x),float(-y))
     self.assertFalse(any(.201<v<2.1 for v in h),(name,x,y,h))
 def test_ray_control(self):
  f=np.array([[[-1,2,-1],[1,2,-1],[0,2,1]]],float);self.assertEqual(c.heights(f,0,0),[2]);self.assertEqual(c.heights(f,5,0),[])
if __name__=='__main__':unittest.main(verbosity=2)
