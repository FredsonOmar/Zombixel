"""Actual candidate mutation regressions for conveyor contact coverage."""
from pathlib import Path
import unittest
import numpy as np
import test_geometry as g
import test_joints as j

class Contacts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=g.collect(Path(__file__).resolve().parents[2]/'output/industrial-inclined-conveyor/staging/final-a.glb')
    def reject_removed(self,name):
        result=j.inspect([(n,f) for n,f in self.nodes if n!=name]);self.assertFalse(result['passed'],'Missing component silently accepted: '+name)
    def test_missing_footplate(self):self.reject_removed('Footplate_Low_Left')
    def test_missing_roller_bracket(self):self.reject_removed('RollerBracket_2_Left')
    def test_missing_brace(self):self.reject_removed('Brace_Low')
    def test_support_raised_one_centimetre(self):
        nodes=[(n,f+np.array([0,0,.01]) if n=='Support_Low_Left' else f) for n,f in self.nodes]
        self.assertFalse(j.inspect(nodes)['passed'],'Support with 1cm gap still accepted')
    def test_real_candidate(self):self.assertTrue(j.inspect(self.nodes)['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
