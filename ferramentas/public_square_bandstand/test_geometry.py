"""Geometry checks against transformed exported GLB triangles, not source bounds."""
import importlib.util, sys, unittest, math
from collections import Counter
from pathlib import Path
import numpy as np
import audit_export as api
R=api.ROOT
# Reuse shared scene traversal and downward ray intersection on actual triangles.
# Loading by exact path must not prepend another asset's tests to sys.path.
spec=importlib.util.spec_from_file_location('shared_roof_contacts',R/'ferramentas/neighborhood_garage_row/test_roof_contacts.py')
contact=importlib.util.module_from_spec(spec);spec.loader.exec_module(contact);contact.api=api.shared
class BandstandTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.report=api.audit();cls.meshes=contact.triangles(api.MODEL)
 def test_shared_integrity_and_tangents(self):
  self.assertTrue(self.report['passed'],self.report)
  self.assertEqual(self.report['glb']['statistics']['degenerate_triangles'],0)
  self.assertEqual(self.report['glb']['statistics']['images'],self.report['glb']['statistics']['decoded_images'])
  self.assertEqual(self.report['tangent']['bad_corners'],0)
 def test_column_contacts(self):
  m=self.meshes
  for i in range(8):
   base=m['ColumnBase_%d'%i];column=m['Column_%d'%i];capital=m['Capital_%d'%i];support=m['RoofSupport_%d'%i]
   x,z=column[:,:,0].mean(),column[:,:,2].mean()
   self.assertAlmostEqual(max(contact.heights(m['Deck edging'],x,z)),base[:,:,1].min(),places=5)
   self.assertAlmostEqual(base[:,:,1].max(),column[:,:,1].min(),places=5)
   self.assertAlmostEqual(column[:,:,1].max(),capital[:,:,1].min(),places=5)
   self.assertAlmostEqual(capital[:,:,1].max(),support[:,:,1].min(),places=5)
   ring=contact.heights(m['Ring_%d'%i],x,z);post=contact.heights(support,x,z)
   self.assertTrue(ring and post)
   self.assertLessEqual(max(min(ring),min(post)),min(max(ring),max(post))+1e-5)
   roof=contact.heights(m['Roof solid'],x,z);self.assertEqual(len({round(h,4) for h in roof}),2)
   self.assertLessEqual(min(post)-1e-5,min(roof));self.assertLessEqual(min(roof),max(post)+1e-5)
 def test_deck_unique_visible_top(self):
  m=self.meshes
  # 25 interior samples of actual triangles; avoid the polygon edge.
  for x in (-1.6,-.8,0,.8,1.6):
   for z in (-1.6,-.8,0,.8,1.6):
    base=contact.heights(m['Base'],x,z); deck=contact.heights(m['Deck edging'],x,z)
    self.assertTrue(base and deck)
    self.assertAlmostEqual(max(base),.50,places=5)
    self.assertAlmostEqual(max(deck),.54,places=5)
    self.assertGreater(max(deck)-max(base),.039)
  # Stair ends butt against the deck's near polygon edge, without top overlap.
  self.assertAlmostEqual(m['Step_3'][:,:,2].min(),m['Deck edging'][:,:,2].max(),places=5)
 def test_radial_rafters_meet_roof_and_supports(self):
  m=self.meshes
  self.assertEqual(len([k for k in m if k.startswith('Rafter_')]),8)
  for i in range(8):
   a=math.radians(22.5+45*i)
   for r in (.3,1.,2.,2.4):
    x,z=r*math.cos(a),-r*math.sin(a)
    roof=contact.heights(m['Roof solid'],x,z); beam=contact.heights(m['Rafter_%d'%i],x,z)
    self.assertTrue(roof and beam,(i,r))
    # Rafter protrudes below the underside and intersects the roof thickness.
    self.assertLess(min(beam),min(roof));self.assertGreater(max(beam),min(roof))
    self.assertLess(max(beam),max(roof))
   x,z=2.45*math.cos(a),-2.45*math.sin(a)
   beam=contact.heights(m['Rafter_%d'%i],x,z);post=contact.heights(m['RoofSupport_%d'%i],x,z)
   self.assertTrue(beam and post)
   self.assertLessEqual(max(min(beam),min(post)),min(max(beam),max(post))+1e-5)
 def test_steps_solid_support_and_access(self):
  m=self.meshes
  for i in range(1,4):
   step=m['Step_%d'%i];self.assertAlmostEqual(step[:,:,1].min(),0,places=6)
   self.assertAlmostEqual(step[:,:,1].max(),i*.18,places=5)
  # Real triangles on a central approach line: ground then three risers then deck.
  for z,expected in [(3.55,.18),(3.2,.36),(2.85,.54),(2.3,.54)]:
   hits=[h for name,faces in m.items() if name.startswith(('Step_','Base','Deck edging')) for h in contact.heights(faces,0,z)]
   self.assertAlmostEqual(max(hits),expected,places=5)
  # The entry interval contains no rail/baluster triangles over the walking corridor.
  self.assertFalse(any(n.startswith(('Rail_5','Baluster_5')) for n in m))
  for name,faces in m.items():
   if name.startswith(('Rail_','Baluster_')):
    self.assertFalse((np.abs(faces[:,:,0])<.5).any() and ((faces[:,:,2]>2.20)&(faces[:,:,2]<3.55)).any(),name)
 def test_step_solids_butt_without_positive_volume_overlap(self):
  steps=[self.meshes['Step_%d'%i] for i in (1,2,3)]
  for a,b in zip(steps,steps[1:]):
   overlap=np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))-np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))
   self.assertFalse(np.all(overlap>1e-5),overlap)
   self.assertAlmostEqual(a[:,:,2].min(),b[:,:,2].max(),places=5)
 def test_roof_closed_and_faces_outward(self):
  roof=self.meshes['Roof solid'];edges=Counter()
  for tri in roof:
   p=[tuple(round(float(v),5) for v in row) for row in tri]
   for i in range(3):edges[tuple(sorted((p[i],p[(i+1)%3])))]+=1
   n=np.cross(tri[1]-tri[0],tri[2]-tri[0]); center=tri.mean(axis=0)
   # glTF Y-up; upward/downward slopes, fascia points radially outward.
   if abs(n[1])>1e-6:
    self.assertGreater(n[1],0) if tri[:,1].max()>4.3 else self.assertLess(n[1],0)
   else:self.assertGreater(n[0]*center[0]+n[2]*center[2],0)
  self.assertTrue(all(v==2 for v in edges.values()),edges)
  self.assertEqual(len(roof),32)
 def test_observer_controls(self):
  face=np.array([[[-1,2,-1],[1,2,-1],[0,2,1]]],float)
  self.assertEqual(contact.heights(face,0,0),[2.]);self.assertEqual(contact.heights(face,4,0),[])
if __name__=='__main__':unittest.main(verbosity=2)
