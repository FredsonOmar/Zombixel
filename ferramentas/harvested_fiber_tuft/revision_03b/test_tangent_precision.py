"""Revision03B raw tangent XYZ must be finite/unit/nonzero before W repair."""
from pathlib import Path
import importlib.util,os,unittest
ROOT=Path(__file__).resolve().parents[3]
INPUT=Path(os.environ.get('FIBER_R03B_INPUT',str(ROOT/'output/harvested-fiber-tuft/refinement-03b/staging/raw-a.glb')))
class Precision(unittest.TestCase):
    def test_no_zero_or_nonorthogonal_tangent_xyz(self):
        p=ROOT/'ferramentas/portable_fuel_container/build.py';s=importlib.util.spec_from_file_location('fiber02_precision',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);r=m.inspect(INPUT)['tangent_audit']
        self.assertEqual(r['bad_length_or_orthogonality_corners'],0,r);self.assertEqual(r['bad_tangent_direction_corners'],0,r)
if __name__=='__main__':unittest.main(verbosity=2)
