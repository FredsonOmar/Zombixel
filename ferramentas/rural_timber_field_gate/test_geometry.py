"""Actual current gate and focused negative controls on transformed triangles."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/rural-timber-field-gate/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_real_geometry(self):self.assertTrue(audit.inspect(self.nodes)['passed'])
    def test_every_required_interface_has_four_negative_controls(self):
        report=audit.controls(self.nodes)
        self.assertTrue(report['passed'])
        self.assertEqual(len(report['flat_interfaces']),30)
        self.assertEqual(len(report['diagonal_interfaces']),6)
    def test_missing_post_rejected(self):
        self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!='outer_post_r'])['passed'])
    def test_hinge_loses_specific_post_end(self):
        nodes=[(n,f+np.array([.002,0,0]) if n=='cosmetic_hinge_r_1' else f) for n,f in self.nodes]
        result=audit.inspect(nodes)
        self.assertFalse(result['passed'])
        self.assertIn('Incomplete interface cosmetic_hinge_r_1 -> outer_post_r',result['errors'])
    def test_left_hinge_leaf_end_separated(self):
        nodes=[(n,f+np.array([-.002,0,0]) if n=='cosmetic_hinge_l_2' else f) for n,f in self.nodes]
        result=audit.inspect(nodes)
        self.assertFalse(result['passed'])
        self.assertIn('Incomplete interface cosmetic_hinge_l_2 -> outer_stile_l',result['errors'])
    def test_ground_lift_rejected(self):
        self.assertFalse(audit.inspect([(n,f+[0,0,.002]) for n,f in self.nodes])['passed'])
    def test_both_diagonal_patches_detach(self):
        result=audit.inspect([(n,f+[0,.002,0] if n.startswith('rear_diagonal') else f) for n,f in self.nodes])
        self.assertFalse(result['passed'])
        self.assertTrue(all(not row['passed'] for row in result['diagonal_interfaces']))
    def test_reduced_diagonal_cannot_shrink_nominal_target(self):
        by=dict(self.nodes);sat=audit.common.helper()
        changed=by['rear_diagonal_r'].copy()
        changed[:,:,2]=.815+(changed[:,:,2]-.815)*.3
        area=audit.patch_area(changed,by['rail_1_r'],sat)
        required=audit.nominal_diagonal_band_area(1,sat)
        self.assertGreater(required-area,1e-5)
    def test_real_support_triangle_removal_detected(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['footing_r']
        _,normal,_=sat.data(f)
        index=int(np.flatnonzero(normal[:,2]>.999)[0])
        removed=np.delete(f,index,axis=0)
        self.assertFalse(audit.planar.coverage(by['outer_post_r'],removed,2,-1,sat)['passed'])
    def test_gap_ray_detects_added_blocker_without_name_filter(self):
        faces=np.concatenate([f for _,f in self.nodes])
        self.assertFalse(any(-.15<y<.15 for y in audit.ray_hits_y(faces,0.,.8)))
        blocker=np.array([[[-.1,0,.6],[.1,0,.6],[.1,0,1.]], [[-.1,0,.6],[.1,0,1.],[-.1,0,1.]]])
        self.assertTrue(any(-.15<y<.15 for y in audit.ray_hits_y(np.concatenate([faces,blocker]),0.,.8)))

if __name__=='__main__':unittest.main(verbosity=2)
