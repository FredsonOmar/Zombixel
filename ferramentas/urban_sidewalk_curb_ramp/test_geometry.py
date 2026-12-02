"""Independent street surface/closure/mouth and two lowered curbs."""
from pathlib import Path
import importlib.util,os,unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
INPUT=Path(os.environ.get('CURB_INPUT',str(ROOT/'output/urban-sidewalk-curb-ramp/staging/final-pair-b.glb')))
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=HERE/'check_geometry.py';cls.q=None
        if p.exists():
            s=importlib.util.spec_from_file_location('curb_geometry_test',p);cls.q=importlib.util.module_from_spec(s);s.loader.exec_module(cls.q);cls.nodes=cls.q.g.collect(INPUT)
    def test_independent_full_surface(self):
        self.assertIsNotNone(self.q,'Independent street observer missing');r=self.q.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(r['mesh_nodes'],1)
    def test_two_opposed_depressions(self):
        self.assertIsNotNone(self.q,'Independent street observer missing');r=self.q.depressions(self.nodes[0][1]);self.assertTrue(r['passed'],r)
    def test_ground_and_position_negative_controls(self):
        for delta in ((0,0,.002),(0,0,-.002),(.002,0,0)):
            self.assertFalse(self.q.inspect([(n,f+delta) for n,f in self.nodes])['passed'])
    def test_missing_and_reversed_surface(self):
        name,f=self.nodes[0];self.assertFalse(self.q.inspect([(name,f[1:])])['passed']);altered=f.copy();altered[0]=altered[0,::-1];self.assertFalse(self.q.inspect([(name,altered)])['passed'])
    def test_old_straight_is_not_a_curb_ramp(self):
        old=self.q.g.collect(ROOT/'assets/environment_3d/urban_street_kit/straight/model.glb');self.assertFalse(self.q.depressions(old[0][1])['passed'])
if __name__=='__main__':unittest.main(verbosity=2)
