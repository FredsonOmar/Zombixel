"""Actual strands must match independent tapered wave surfaces and stay separate."""
from pathlib import Path
import importlib.util,unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(__file__).with_name('check_geometry.py');s=importlib.util.spec_from_file_location('fiber_current_observer',p);cls.m=importlib.util.module_from_spec(s);s.loader.exec_module(cls.m);cls.nodes=cls.m.g.collect(ROOT/'output/harvested-fiber-tuft/staging/final-b.glb')
    def test_nominal_and_datum_of_actual_raw(self):
        p=Path(__file__).with_name('check_geometry.py');self.assertTrue(p.is_file(),'Independent fiber observer not implemented')
        s=importlib.util.spec_from_file_location('fiber_observer',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
        r=m.inspect(m.g.collect(ROOT/'output/harvested-fiber-tuft/staging/raw-a.glb'));self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['strands']),9);self.assertEqual(len(r['datum']),45)
    def test_actual_final_surfaces_and_caps(self):
        r=self.m.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['separation']),36);self.assertEqual(len(r['end_rays']),18)
    def test_each_strand_negative_controls(self):
        r=self.m.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['strands']),9)
    def test_missing_each_strand_rejected(self):
        for name,_ in self.nodes:self.assertFalse(self.m.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_exact_strand_topology_euler_two(self):
        r=self.m.inspect(self.nodes)
        for s in r['strands']:self.assertTrue(s['topology']['passed']);self.assertEqual(s['topology']['euler'],2)
    def test_raised_and_buried_entire_group(self):
        for dz in (.0002,-.0002):self.assertFalse(self.m.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_doubled_strip_is_not_separate(self):
        name,f=self.nodes[0];self.assertTrue(any(not r['passed'] for r in self.m.separation(self.nodes+[('duplicate',f.copy())])))
    def test_wave_height_not_only_overall_bounds(self):
        name,f=self.nodes[0];f=f.copy();f[0,0,1]+=.0002;self.assertFalse(self.m.shape(name,f)['passed'])
    def test_taper_not_solid_uniform_rod(self):
        name,f=self.nodes[0];f=f.copy();idx=np.argmin(f[:,:,0]);tri,corner=divmod(int(idx),3);f[tri,corner,2]+=.0002;self.assertFalse(self.m.shape(name,f)['passed'])
    def test_each_cap_removed(self):
        for name,f in self.nodes:
            v=self.m.nominal(name)[0]
            for end in (0,8):
                mask=np.all(abs(f[:,:,0]-v[end*8,0])<self.m.EPS,axis=1);self.assertEqual(int(mask.sum()),6)
                changed=f[~mask];self.assertFalse(self.m.shape(name,changed)['passed']);self.assertTrue(any(not r['passed'] for r in self.m.end_rays([(name,changed)]) if r['end']==end))
if __name__=='__main__':unittest.main(verbosity=2)
