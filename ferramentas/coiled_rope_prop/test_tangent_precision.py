"""Resource precision before W repair; changing handedness cannot fix XYZ."""
from pathlib import Path
import importlib.util,os,unittest
ROOT=Path(__file__).resolve().parents[2]
PATH=Path(os.environ.get('ROPE_PRECISION_INPUT',str(ROOT/'output/coiled-rope-prop/staging/final-b.glb')))

def report():
    spec=importlib.util.spec_from_file_location('rope_precision_inspector',ROOT/'ferramentas/portable_fuel_container/build.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.inspect(PATH)['tangent_audit']
class Precision(unittest.TestCase):
    def test_raw_tangent_unit_orthogonal_before_any_w_repair(self):
        r=report();self.assertEqual(r['bad_length_or_orthogonality_corners'],0,r)
if __name__=='__main__':unittest.main(verbosity=2)
