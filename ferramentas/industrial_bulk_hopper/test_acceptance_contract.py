"""Regression for previously uncovered hopper support removal."""
from pathlib import Path
import unittest
import geometry_common as c
import test_joints as joints

class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes=c.collect(c.ROOT/'output/industrial-bulk-hopper/staging/final-b.glb')
    def test_removed_outrigger_is_rejected(self):
        victim=next(n for n,_ in self.nodes if n.startswith('frame_outrigger_'))
        result=joints.run([(n,f) for n,f in self.nodes if n!=victim])
        self.assertFalse(result['passed'],'Removed load-transfer outrigger still passes acceptance')
    def test_valid_model_reports_explicit_mutation_controls(self):
        result=joints.run(self.nodes)
        self.assertTrue(result['passed'],result['errors'])
        self.assertEqual(set(result.get('support_negative_controls',{})),{'missing_footing','raised_leg','raised_wall','missing_outrigger','detached_outrigger'})
        self.assertTrue(all(result['support_negative_controls'].values()))

if __name__=='__main__':unittest.main(verbosity=2)
