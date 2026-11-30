"""Actual shelter observers reject frozen defects and geometric mutations."""
from pathlib import Path
import unittest
import numpy as np
import geometry_common as c
import test_geometry as g
import test_joints as j

class ResourceContacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[2];cls.nodes=c.collect(root/'output/rural-firewood-shelter/staging/final-b.glb')
        cls.old=c.collect(root/'output/rural-firewood-shelter/pre-parent-validation/final-b.glb')
    def test_current_geometry_passes(self):self.assertTrue(g.run(self.nodes)['passed'])
    def test_current_joints_pass(self):self.assertTrue(j.run(self.nodes)['passed'])
    def test_frozen_defect_still_fails(self):
        self.assertFalse(g.run(self.old)['passed']);self.assertFalse(j.run(self.old)['passed'])
    def test_missing_header(self):self.assertFalse(g.inspect([(n,f) for n,f in self.nodes if n!='header_front'])['passed'])
    def test_real_duplicate(self):self.assertFalse(j.run(self.nodes+[('duplicated',self.nodes[0][1].copy())])['passed'])
    def test_raised_post_rejected(self):
        changed=[(n,f+np.array([0,0,.03]) if n=='post_en' else f) for n,f in self.nodes]
        self.assertFalse(j.inspect(changed,j.helper())['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
