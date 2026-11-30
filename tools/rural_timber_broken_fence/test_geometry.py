"""Damaged bay: four real fracture ends and absent central rail sections."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/rural-timber-broken-fence/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),8);self.assertEqual(len(r['ground']),8);self.assertEqual(len(r['fracture_endpoints']),4)
    def test_eight_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),8)
    def test_each_piece_missing(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_raised_and_buried_whole_assembly(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_retained_stub_attachment_required(self):
        for name in audit.FRACTURES:
            left=name.endswith('left');post='post_left' if left else 'post_right';dx=.002 if left else -.002
            r=audit.inspect([(n,f+[dx,0,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Incomplete supported face '+name+' -> '+post,r['errors'])
    def test_gap_and_positive_rays(self):
        r=audit.inspect(self.nodes);self.assertEqual(len(r['gap_rays']),32);self.assertEqual(len(r['positive_rail_rays']),9);self.assertTrue(all(row['passed'] for row in r['gap_rays']+r['positive_rail_rays']))
    def test_partial_supported_face_cannot_shrink_target(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['post_left'];_,n,_=sat.data(f);i=int(np.flatnonzero(n[:,2]<-.999)[0]);by['post_left']=np.delete(f,i,axis=0)
        self.assertFalse(audit.interface('post_left','footing_left',2,-1,.16*.16,by,sat)['passed'])
    def test_real_oblique_prism_duplicate_detected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('synthetic_duplicate',dict(self.nodes)['middle_left'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])
    def test_middle_missing_section_cap_rejected_by_same_gap_observer(self):
        faces=np.concatenate([f for _,f in self.nodes]);block=dict(self.nodes)['bottom_rail']+[0,0,.4];gaps,_=audit.bay_rays(np.concatenate([faces,block]));self.assertTrue(any(not r['passed'] for r in gaps if abs(r['x'])<=.15 and .75<r['z']<.85))
    def test_each_square_cut_wrong(self):
        for name,(z,bottom,top) in audit.FRACTURES.items():
            changed=[]
            for n,f in self.nodes:
                f=f.copy()
                if n==name:
                    cut=f[:,:,0]>-.8 if name.endswith('left') else f[:,:,0]<.8;f[:,:,0][cut]=bottom
                changed.append((n,f))
            r=audit.inspect(changed);self.assertFalse(r['passed']);self.assertIn('Nominal complete-prism geometry differs '+name,r['errors'])

if __name__=='__main__':unittest.main(verbosity=2)
