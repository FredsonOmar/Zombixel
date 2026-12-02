"""Pump acceptance against parent-only artistic dimensions, no producer imports."""
from pathlib import Path
import importlib.util,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=HERE/'check_geometry.py';cls.q=None
        if path.exists():
            s=importlib.util.spec_from_file_location('pump_qa_test',path);cls.q=importlib.util.module_from_spec(s);s.loader.exec_module(cls.q)
    def test_exact_nominal_fixture(self):
        self.assertIsNotNone(self.q,'Independent parent-only pump observer not implemented')
        r=self.q.inspect(self.q.fixture());self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['shapes']),9);self.assertEqual(len(r['interfaces']),8)
    def test_actual_glb_and_negative_controls(self):
        nodes=self.q.g.collect(ROOT/'output/rural-hand-pump/staging/final-pair-b.glb');r=self.q.inspect(nodes);self.assertTrue(r['passed'],r['errors']);self.assertTrue(self.q.controls(nodes)['passed'])
if __name__=='__main__':unittest.main(verbosity=2)
