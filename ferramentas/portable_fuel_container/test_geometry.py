"""Real original prop: nominal chamfer/circular caps, six supports and handle opening."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/portable-fuel-container/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),6);self.assertEqual(len(r['datum']),9);self.assertTrue(r['opening_volume']['passed'])
    def test_six_interfaces_four_mutations_each(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['interfaces']),6)
    def test_each_part_required(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'],name)
    def test_raised_and_buried(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_body_chamfer_not_same_aabb_box(self):
        self.assertFalse(audit.shape('body',audit.box([-.16,-.11,0],[.16,.11,.42]))['passed'])
    def test_neck_wrong_radius_rejected(self):
        f=dict(self.nodes)['neck'];center=np.array([.10,-.065,0]);changed=(f-center)*[1.05,1.05,1]+center
        self.assertFalse(audit.shape('neck',changed)['passed'])
    def test_each_interface_loses_contributing_piece_and_support_triangle(self):
        by=dict(self.nodes);sat=audit.common.helper()
        for a,b,axis,sign,target in audit.relations():
            for name in (a,b):
                f=by[name];bad=[]
                for i in range(len(f)):
                    changed=dict(by);changed[name]=np.delete(f,i,axis=0);bad.append(not audit.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(bad),(a,b,name))
    def test_lid_partial_support_loss(self):
        by=dict(self.nodes);by['lid']=by['lid']+[.02,0,0];target=audit.relations()[-1][-1]
        p=audit.interface('neck','lid',2,1,target,by,audit.common.helper());self.assertFalse(p['passed']);self.assertGreater(p['covered_area_m2'],0);self.assertLess(p['covered_area_m2'],p['required_area_m2']-p['area_tolerance_m2'])
    def test_handle_blocked_and_removed(self):
        sat=audit.common.helper();block=('blocker',audit.box([-.05,-.015,.43],[.05,.015,.48]));nodes=self.nodes+[block]
        self.assertFalse(audit.opening_volume(nodes,sat)['passed']);self.assertTrue(any(not r['passed'] for r in audit.opening_rays(np.concatenate([f for _,f in nodes]))));self.assertTrue(audit.opening_volume(self.nodes,sat)['passed'])
    def test_off_ray_handle_blocker(self):
        sat=audit.common.helper();block=('off_ray_blocker',audit.box([.008,-.01,.45],[.012,.01,.452]));nodes=self.nodes+[block]
        self.assertTrue(all(r['passed'] for r in audit.opening_rays(np.concatenate([f for _,f in nodes]))));self.assertFalse(audit.opening_volume(nodes,sat)['passed'])
    def test_real_round_part_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['lid'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
