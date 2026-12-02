"""Closed opaque two-leaf window: actual candidate and local interface mutations."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/timber-closed-window-insert/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),15);self.assertEqual(len(r['datum']),4)
    def test_fifteen_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['interfaces']),15)
    def test_missing_each_piece(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'],name)
    def test_raised_and_buried_authoring_datum(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_leaf_requires_three_frame_patches(self):
        for side in ('left','right'):
            name='leaf_'+side;r=audit.inspect([(n,f+[0,-.002,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed'])
            for support in ('jamb_'+side,'sill','lintel'):self.assertIn('Incomplete supported face '+name+' -> '+support,r['errors'])
    def test_each_patch_rejects_contributing_triangle_loss(self):
        sat=audit.common.helper();by=dict(self.nodes)
        for a,b,axis,sign,target in audit.relations():
            for name in (a,b):
                f=by[name];loses=[]
                for i in range(len(f)):
                    changed=dict(by);changed[name]=np.delete(f,i,axis=0)
                    loses.append(not audit.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(loses),(a,b,name))
    def test_partial_nominal_leaf_strip_loss(self):
        by=dict(self.nodes);by['leaf_left']=by['leaf_left']+[.02,0,0]
        r=audit.interface('leaf_left','jamb_left',1,1,.06*1.48,by,audit.common.helper())
        self.assertFalse(r['passed']);self.assertGreater(r['covered_area_m2'],0);self.assertLess(r['covered_area_m2'],r['required_area_m2']-r['area_tolerance_m2'])
    def test_central_seam_separated_is_not_closed(self):
        by=dict(self.nodes);by['leaf_right']=by['leaf_right']+[.002,0,0]
        self.assertFalse(audit.interface('leaf_left','leaf_right',0,1,.04*1.60,by,audit.common.helper())['passed'])
    def test_each_leaf_removed_same_closure_observer_rejects(self):
        for side in ('left','right'):
            f=np.concatenate([f for n,f in self.nodes if n!='leaf_'+side]);self.assertTrue(any(not r['passed'] for r in audit.leaf_rays(f)))
    def test_real_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['leaf_left'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
