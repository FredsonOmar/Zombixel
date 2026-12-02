import copy, importlib.util, unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('publisher', Path(__file__).with_name('publish.py'))
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
o = p.OUT
args = (o/'builds/rebuild-a/escada_vertical.glb', o/'runs/repeatability-01/receipt.json', o/'audits/rebuild-a.json', o/'runs/repeatability-01/receipt.json', o/'renders/lighting-02/manifest.json', o/'renders/lighting-02/visual-review.json')
class ClearanceGate(unittest.TestCase):
    def test_real_evidence(self):
        self.assertEqual(p.validate(*args)[1], '93f35f185d97b3a903c06c43c558701b6032234e8e7e4afec7bd1aa1d21db525')
    def test_invalid_receipts_rejected(self):
        original = p.load
        path = (o/'clearance-supplement/receipt.json').resolve()
        for kind in ('failed', 'wrong_hash', 'missing_check', 'failed_control', 'wrong_helper'):
            def mutated(q):
                data = original(q)
                if Path(q).resolve() == path:
                    data = copy.deepcopy(data)
                    if kind == 'failed': data['passed'] = False
                    if kind == 'wrong_hash': data['sha256'] = '0'*64
                    if kind == 'missing_check': del data['checks']['candidate_prism_clear']
                    if kind == 'failed_control': data['controls']['obstruction_detected'] = False
                    if kind == 'wrong_helper': data['helper_sha256'] = '0'*64
                return data
            with self.subTest(kind=kind), patch.object(p, 'load', side_effect=mutated), self.assertRaises(ValueError): p.validate(*args)
if __name__ == '__main__': unittest.main(verbosity=2)
