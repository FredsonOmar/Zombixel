"""Acceptance regressions on actual current/frozen buffer-stop geometry."""
from pathlib import Path
import unittest
import numpy as np
import geometry_common as c
import test_geometry as g
import test_joints as j

class ExportedAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out=Path(__file__).resolve().parents[2]/'output/railway-buffer-stop'
        cls.nodes=c.collect(out/'staging/final-b.glb');cls.rejected=c.collect(out/'pre-parent-validation/raw-a.glb')
    def test_current_apertures(self):self.assertTrue(g.inspect(self.nodes)['passed'])
    def test_current_supports(self):self.assertTrue(j.run(self.nodes)['passed'])
    def test_frozen_intersection_rejected(self):self.assertFalse(j.run(self.rejected)['passed'])
    def test_base_removed(self):self.assertFalse(j.inspect([(n,f) for n,f in self.nodes if n!='base_left'],j.helper())['passed'])
    def test_frame_raised(self):
        nodes=[(n,f+np.array([0,0,.03]) if n=='frame_front_left' else f) for n,f in self.nodes]
        self.assertFalse(j.inspect(nodes,j.helper())['passed'])
    def test_pad_detached(self):
        nodes=[(n,f+np.array([0,-.03,0]) if n=='pad_left' else f) for n,f in self.nodes]
        self.assertFalse(j.inspect(nodes,j.helper())['passed'])
    def test_actual_aperture_cap_rejected(self):
        cap=np.array([[[0,-.4,.5],[0,.4,.5],[0,.4,1.2]],[[0,-.4,.5],[0,.4,1.2],[0,-.4,1.2]]])
        self.assertFalse(g.inspect(self.nodes+[('synthetic_cap',cap)])['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
