"""Real boarded door: both board ends, solid leaf and intentional depth void."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/timber-boarded-door-insert/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),12);self.assertEqual(len(r['datum']),8)
    def test_twelve_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),12)
    def test_missing_each_piece(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_raised_and_buried_authoring_datum(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_crossboard_requires_both_runners(self):
        for i in (1,2,3):
            name=f'crossboard_{i}';r=audit.inspect([(n,f+[0,-.002,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed'])
            for side in ('left','right'):self.assertIn('Incomplete supported face '+name+' -> runner_'+side,r['errors'])
    def test_leaf_mount_strip_cannot_shrink(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['leaf'];ids=np.flatnonzero(sat.data(f)[1][:,1]>.999);lost=[]
        for i in ids:
            changed=dict(by);changed['leaf']=np.delete(f,i,axis=0);lost.append(not audit.interface('leaf','jamb_left',1,1,.06*2.07,changed,sat)['passed'])
        self.assertTrue(any(lost))
    def test_crossboard_fixed_patch_partial_lateral_loss(self):
        by=dict(self.nodes);by['crossboard_2']=by['crossboard_2']+[.02,0,0]
        p=audit.interface('crossboard_2','runner_left',1,1,.09*.20,by,audit.common.helper());self.assertFalse(p['passed']);self.assertGreater(p['covered_area_m2'],0);self.assertLess(p['covered_area_m2'],p['required_area_m2']-p['area_tolerance_m2'])
    def test_depth_gap_blocker_and_removal(self):
        faces=np.concatenate([f for _,f in self.nodes]);self.assertTrue(all(r['passed'] for r in audit.depth_rays(faces)))
        block=audit.box([-.49,-.135,.41],[.49,-.105,.59]);bad=audit.depth_rays(np.concatenate([faces,block]));self.assertTrue(any(not r['passed'] for r in bad));self.assertTrue(all(r['passed'] for r in audit.depth_rays(faces)))
    def test_leaf_removed_same_observer_rejects(self):
        faces=np.concatenate([f for n,f in self.nodes if n!='leaf']);self.assertTrue(any(not r['passed'] for r in audit.leaf_rays(faces)))
    def test_real_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['crossboard_1'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
