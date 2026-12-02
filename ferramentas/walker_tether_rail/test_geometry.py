"""Actual tether prop: exact supports and open-loop controls, no gameplay claims."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/walker-tether-rail/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),14);self.assertEqual(len(r['ground']),8)
    def test_fourteen_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),14)
    def test_each_piece_missing(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_raised_and_buried_whole_assembly(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_outer_bar_terminal_required(self):
        for name in ('standoff_1','standoff_2'):
            r=audit.inspect([(n,f+[0,.002,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Incomplete supported face '+name+' -> outer_bar',r['errors'])
    def test_genuine_loop_aperture_and_cap(self):
        faces=np.concatenate([f for _,f in self.nodes]);self.assertTrue(all(r['passed'] for r in audit.clear_loop(faces)))
        cap=audit.box([-.92,-.23,.80],[-.88,-.12,.92]);self.assertTrue(all(not r['passed'] for r in audit.clear_loop(np.concatenate([faces,cap]))))
    def test_partial_supported_face_cannot_redefine_target(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['rail_1'];_,n,_=sat.data(f);i=int(np.flatnonzero(n[:,0]<-.999)[0]);by['rail_1']=np.delete(f,i,axis=0)
        self.assertFalse(audit.interface('rail_1','post_l',0,-1,.09*.1,by,sat)['passed'])
    def test_real_box_duplicate_detected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('synthetic_duplicate',dict(self.nodes)['outer_bar'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])
    def test_rail_filler_rejected(self):
        r=audit.inspect([(n,audit.box([-.8,-.045,.45],[.8,.045,.85]) if n=='rail_1' else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Fence rail gap blocked',r['errors'])
    def test_wrong_post_height_rejected(self):
        r=audit.inspect([(n,f*np.array([1,1,.95]) if n=='post_r' else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Nominal complete-box geometry differs post_r',r['errors'])

if __name__=='__main__':unittest.main(verbosity=2)
