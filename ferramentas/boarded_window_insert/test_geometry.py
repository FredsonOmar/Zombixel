"""Boarded insert acceptance: rectangular opening, fixed mounting patches and datum."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/boarded-window-insert/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),10);self.assertEqual(len(r['datum']),4)
    def test_all_ten_required_interfaces_with_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),10)
    def test_each_board_attachment_required(self):
        for name in ('board_1','board_2','board_3'):
            r=audit.inspect([(n,f+[0,-.002,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed'])
            for side in ('left','right'):self.assertIn('Incomplete supported face '+name+' -> jamb_'+side,r['errors'])
    def test_missing_each_piece(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_raised_or_buried_authoring_datum(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_patch_cannot_shrink_when_board_face_removed(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['board_1'];normals=sat.data(f)[1];candidates=np.flatnonzero(normals[:,1]>.999)
        lost=[]
        for i in candidates:
            changed=dict(by);changed['board_1']=np.delete(f,i,axis=0)
            lost.append(not audit.interface('board_1','jamb_left',1,1,.024,changed,sat)['passed'])
        self.assertTrue(any(lost))
    def test_jamb_front_face_removal_rejected_at_patch(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['jamb_left'];ids=np.flatnonzero(sat.data(f)[1][:,1]<-.999);lost=[]
        for i in ids:
            changed=dict(by);changed['jamb_left']=np.delete(f,i,axis=0)
            lost.append(not audit.interface('board_1','jamb_left',1,1,.024,changed,sat)['passed'])
        self.assertTrue(any(lost))
    def test_open_strips_cap_rejected_by_same_observer(self):
        faces=np.concatenate([f for _,f in self.nodes]);rows,_=audit.opening_rays(faces);self.assertTrue(all(r['passed'] for r in rows))
        cap=dict(self.nodes)['board_1']+[0,0,.30];rows,_=audit.opening_rays(np.concatenate([faces,cap]));self.assertTrue(any(not r['passed'] for r in rows))
    def test_real_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['board_1'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['same_facing_coplanar_overlaps'])
    def test_sideways_partial_mount_loss_rejected(self):
        by=dict(self.nodes);by['board_2']=by['board_2']+[.02,0,0];self.assertFalse(audit.interface('board_2','jamb_left',1,1,.024,by,audit.common.helper())['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
