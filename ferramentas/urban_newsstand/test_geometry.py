"""Finite tests on transformed exported triangles, not a physics certification."""
import importlib.util,sys,unittest
from pathlib import Path
import numpy as np
import build_all as api
sys.modules['audit_export']=api.shared
s=importlib.util.spec_from_file_location('contacts',api.R/'ferramentas/neighborhood_garage_row/test_roof_contacts.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
p=Path(sys.argv.pop(1))
class Geometry(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m=c.triangles(p)
 def test_roof_support(self):
  for name,points in [('Rear wall',[(x,-1.04) for x in (-1,0,1)]),('Left wall',[(-1.44,z) for z in (-.7,0,.7)]),('Right wall',[(1.44,z) for z in (-.7,0,.7)]),('Front lintel',[(x,1.04) for x in (-1,0,1)])]:
   for x,z in points:
    a=c.heights(self.m[name],x,z);b=c.heights(self.m['Roof deck'],x,z);self.assertTrue(a and b);self.assertAlmostEqual(max(a),min(b),places=5)
 def test_recess_openings(self):
  # In glTF: front = +Z, up = +Y. Swap axes to cast along Z.
  def hits(face,x,y):return c.heights(face[:,:,[0,2,1]],x,y)
  for x in (-.9,-.7,-.5,.5,.7,.9):
   for y in (.82,1.18,1.52,1.87):
    for n in ('Front lower','Front lintel','Front pier','Front pier.001','Front pier.002'):
     self.assertFalse(any(z>.95 for z in hits(self.m[n],x,y)),(n,x,y))
    backs=[v for n,f in self.m.items() if n.startswith('Recess_') and n.endswith('_back') for v in hits(f,x,y)]
    self.assertTrue(backs);self.assertGreater(1.10-max(backs),.20)
 def test_drain_contact(self):
  a=c.heights(self.m['Gutter'],1.4,-1.34);b=c.heights(self.m['Downpipe'],1.4,-1.34);self.assertTrue(a and b);self.assertAlmostEqual(min(a),max(b),places=5)
 def test_observer(self):
  a=np.array([[[-1,2,-1],[1,2,-1],[0,2,1]]],float);self.assertEqual(c.heights(a,0,0),[2]);self.assertEqual(c.heights(a,5,0),[])
if __name__=='__main__':unittest.main(verbosity=2)
