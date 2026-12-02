"""Actual twelve-piece L corner: required supports, both bays and open interior."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/rural-timber-corner-fence/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),15);self.assertEqual(len(r['ground']),12)
    def test_fifteen_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),15)
    def test_each_piece_missing(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_raised_and_buried_whole_assembly(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_corner_terminal_required(self):
        for axis in (0,1):
            for i in (1,2,3):
                name=f'{"x" if axis==0 else "y"}_rail_{i}';delta=np.zeros(3);delta[axis]=.002
                r=audit.inspect([(n,f+delta if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Incomplete supported face '+name+' -> post_corner',r['errors'])
    def test_twenty_four_gap_rays(self):
        r=audit.inspect(self.nodes);self.assertEqual(len(r['gap_rays']),24);self.assertTrue(all(row['passed'] for row in r['gap_rays']))
    def test_partial_supported_face_cannot_shrink_target(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['post_corner'];_,n,_=sat.data(f);i=int(np.flatnonzero(n[:,2]<-.999)[0]);by['post_corner']=np.delete(f,i,axis=0)
        self.assertFalse(audit.interface('post_corner','footing_corner',2,-1,.16*.16,by,sat)['passed'])
    def test_real_box_duplicate_detected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('synthetic_duplicate',dict(self.nodes)['post_corner'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])
    def test_filled_rail_gap_rejected(self):
        changed=[]
        for n,f in self.nodes:
            f=f.copy()
            if n=='x_rail_1':f[:,:,2]=.35+(f[:,:,2]-.35)*4
            changed.append((n,f))
        r=audit.inspect(changed);self.assertFalse(r['passed']);self.assertIn('Fence bay gap blocked',r['errors'])
    def test_wrong_end_post_height_rejected(self):
        r=audit.inspect([(n,f*np.array([1,1,.95]) if n=='post_end_y' else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Nominal complete-box geometry differs post_end_y',r['errors'])

if __name__=='__main__':unittest.main(verbosity=2)
