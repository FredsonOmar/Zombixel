"""Real corral geometry and focused removal/partial-support/clearance controls."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/rural-timber-corral/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),30);self.assertEqual(len(r['ground']),24)
    def test_all_rail_terminal_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),30)
    def test_lift_and_bury_all(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_missing_post(self):
        for name in audit.POSTS:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!='post_'+name])['passed'])
    def test_rear_rail_specific_left_end(self):
        r=audit.inspect([(n,f+[.002,0,0] if n=='rear_rail_2' else f) for n,f in self.nodes])
        self.assertFalse(r['passed']);self.assertIn('Incomplete rail terminal rear_rail_2 -> post_rear_left',r['errors'])
    def test_removed_rail_end_triangle_cannot_shrink_area_target(self):
        by=dict(self.nodes);f=by['front_left_rail_1'];sat=audit.common.helper();_,normal,_=sat.data(f)
        index=int(np.flatnonzero(normal[:,0]>.999)[0]);by['front_left_rail_1']=np.delete(f,index,axis=0)
        self.assertFalse(audit.interface('front_left_rail_1','post_entry_left',0,1,by,sat)['passed'])
    def test_post_nominal_dimensions_independent(self):
        nodes=[(n,f*np.array([1,.97,1]) if n=='post_entry_right' else f) for n,f in self.nodes]
        self.assertFalse(audit.inspect(nodes)['passed'])
    def test_front_access_blocker(self):
        f=np.concatenate([f for _,f in self.nodes]);self.assertFalse(any(-1.7<y<-1.2 for y in audit.axis_hits(f,1,0.,.8)))
        blocker=np.array([[[-.65,-1.43,.1],[.65,-1.43,.1],[.65,-1.43,1.4]],[[-.65,-1.43,.1],[.65,-1.43,1.4],[-.65,-1.43,1.4]]])
        self.assertTrue(any(-1.7<y<-1.2 for y in audit.axis_hits(np.concatenate([f,blocker]),1,0.,.8)))
    def test_interior_floor_or_cap_blocker(self):
        f=np.concatenate([f for _,f in self.nodes]);self.assertEqual(len(audit.g.heights(f,0.,0.)),0)
        for z in (.05,1.5):
            cap=np.array([[[-1.8,-1.2,z],[1.8,-1.2,z],[1.8,1.2,z]],[[-1.8,-1.2,z],[1.8,1.2,z],[-1.8,1.2,z]]])
            self.assertTrue(any(-.1<v<1.7 for v in audit.g.heights(np.concatenate([f,cap]),0.,0.)))
    def test_actual_duplicate_box_detected(self):
        r=audit.common.helper().inspect(self.nodes+[('duplicate',self.nodes[0][1].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
