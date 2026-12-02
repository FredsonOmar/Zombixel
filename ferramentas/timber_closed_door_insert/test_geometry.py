"""Actual door: fixed overlap strips, attached panels and genuinely open grip."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/timber-closed-door-insert/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),12);self.assertEqual(len(r['datum']),8)
    def test_all_twelve_interfaces_with_four_controls(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),12)
    def test_each_piece_missing(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_raised_and_buried_datum(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_leaf_separated_from_each_jamb(self):
        r=audit.inspect([(n,f+[0,-.002,0] if n=='leaf' else f) for n,f in self.nodes]);self.assertFalse(r['passed'])
        for side in ('left','right'):self.assertIn('Incomplete supported face leaf -> jamb_'+side,r['errors'])
    def test_leaf_strip_partial_lateral_loss(self):
        by=dict(self.nodes);by['leaf']=by['leaf']+[.02,0,0]
        self.assertFalse(audit.interface('leaf','jamb_left',1,1,.06*2.07,by,audit.common.helper())['passed'])
    def test_removed_leaf_face_cannot_shrink_patch(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['leaf'];ids=np.flatnonzero(sat.data(f)[1][:,1]>.999);lost=[]
        for i in ids:
            changed=dict(by);changed['leaf']=np.delete(f,i,axis=0);lost.append(not audit.interface('leaf','jamb_left',1,1,.06*2.07,changed,sat)['passed'])
        self.assertTrue(any(lost))
    def test_grip_aperture_and_cap(self):
        faces=np.concatenate([f for _,f in self.nodes]);self.assertTrue(all(r['passed'] for r in audit.grip_rays(faces)))
        cap=audit.box([.435,-.18,1.025],[.465,-.12,1.135]);self.assertTrue(all(not r['passed'] for r in audit.grip_rays(np.concatenate([faces,cap]))))
    def test_both_grip_bar_terminal_contacts_required(self):
        for name in ('standoff_lower','standoff_upper'):
            r=audit.inspect([(n,f+[0,.002,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Incomplete supported face '+name+' -> grip_bar',r['errors'])
    def test_actual_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['leaf'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
