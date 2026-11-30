"""Focused controls on actual exported angled-leg sawbuck geometry."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/rural-log-sawing-trestle/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_real(self):self.assertTrue(audit.inspect(self.nodes)['passed'])
    def test_six_contact_mutation_sets(self):
        r=audit.controls(self.nodes)
        self.assertTrue(r['passed']);self.assertEqual(len(r['tie_interfaces']),4);self.assertEqual(len(r['crossings']),2)
    def test_ground_lift_and_bury_rejected(self):
        for delta in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,delta]) for n,f in self.nodes])['passed'])
    def test_missing_each_leg_rejected(self):
        for target in ('leg_left_1','leg_left_2','leg_right_1','leg_right_2'):
            self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=target])['passed'])
    def test_tie_specific_left_end_separation(self):
        r=audit.inspect([(n,f+[.002,0,0] if n=='longitudinal_tie_1' else f) for n,f in self.nodes])
        self.assertFalse(r['passed']);self.assertIn('Incomplete tie terminal longitudinal_tie_1 -> leg_left_1',r['errors'])
    def test_crossover_separation(self):
        r=audit.inspect([(n,f+[.002,0,0] if n=='leg_left_2' else f) for n,f in self.nodes])
        self.assertFalse(r['passed']);self.assertIn('X crossover patch missing left',r['errors'])
    def test_narrowed_tie_does_not_shrink_nominal_contract(self):
        nodes=[(n,f*np.array([1,.5,1]) if n=='longitudinal_tie_2' else f) for n,f in self.nodes]
        r=audit.inspect(nodes);self.assertFalse(r['passed']);self.assertIn('Nominal bounds differ longitudinal_tie_2',r['errors'])
    def test_ground_triangle_removed(self):
        nodes=[(n,f.copy()) for n,f in self.nodes];name,f=nodes[0]
        index=next(i for i,(n,t) in enumerate(nodes) if n=='leg_left_1');name,f=nodes[index]
        _,normals,_=audit.common.helper().data(f)
        triangle=int(np.flatnonzero(normals[:,2]<-.99)[0]);nodes[index]=(name,np.delete(f,triangle,axis=0))
        self.assertFalse(audit.inspect(nodes)['passed'])
    def test_upper_v_blocker_detected_by_actual_rays(self):
        faces=np.concatenate([f for _,f in self.nodes])
        self.assertFalse(any(-.8<x<.8 for x in audit.rays_x(faces,0.,.85)))
        blocker=np.array([[[0,-.1,.7],[0,.1,.7],[0,.1,1.]],[[0,-.1,.7],[0,.1,1.],[0,-.1,1.]]])
        self.assertTrue(any(-.8<x<.8 for x in audit.rays_x(np.concatenate([faces,blocker]),0.,.85)))
    def test_duplicate_prism_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('synthetic_duplicate',self.nodes[0][1].copy())])
        self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
