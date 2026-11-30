"""Real open-door candidate: both mounting terminals, free aperture and U grip."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/timber-open-door-insert/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),14);self.assertEqual(len(r['datum']),8);self.assertTrue(r['aperture_volume']['passed'])
    def test_all_fourteen_interfaces_with_four_controls(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['interfaces']),14)
    def test_each_piece_missing(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'],name)
    def test_raised_and_buried_datum(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_mount_requires_leaf_and_frame(self):
        by=dict(self.nodes);sat=audit.common.helper()
        for s in ('lower','upper'):
            a='mount_'+s;changed=dict(by);changed[a]=by[a]+[0,-.002,0]
            for b,sign in (('jamb_left',1),('leaf',-1)):self.assertFalse(audit.interface(a,b,1,sign,.09*.12,changed,sat)['passed'])
    def test_partial_mount_to_leaf_loss(self):
        by=dict(self.nodes);by['leaf']=by['leaf']+[-.02,0,0];p=audit.interface('mount_lower','leaf',1,-1,.09*.12,by,audit.common.helper())
        self.assertFalse(p['passed']);self.assertGreater(p['covered_area_m2'],0);self.assertLess(p['covered_area_m2'],p['required_area_m2']-p['area_tolerance_m2'])
    def test_contributing_triangle_removed_from_each_interface_piece(self):
        by=dict(self.nodes);sat=audit.common.helper()
        for a,b,axis,sign,target in audit.relations():
            for name in (a,b):
                f=by[name];failed=[]
                for i in range(len(f)):
                    changed=dict(by);changed[name]=np.delete(f,i,axis=0);failed.append(not audit.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(failed),(a,b,name))
    def test_grip_aperture_and_cap(self):
        faces=np.concatenate([f for _,f in self.nodes]);self.assertTrue(all(r['passed'] for r in audit.grip_rays(faces)))
        cap=audit.box([-1.485,-.12,1.025],[-1.455,-.06,1.135]);self.assertTrue(all(not r['passed'] for r in audit.grip_rays(np.concatenate([faces,cap]))))
    def test_both_grip_bar_terminals_required(self):
        for name in ('standoff_lower','standoff_upper'):
            r=audit.inspect([(n,f+[0,-.002,0] if n==name else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Incomplete supported face '+name+' -> grip_bar',r['errors'])
    def test_aperture_blocker_and_removal(self):
        sat=audit.common.helper();block=('blocker',audit.box([-.40,-.12,.20],[.40,-.08,2.0]));self.assertTrue(audit.aperture_volume(self.nodes,sat)['passed'])
        self.assertFalse(audit.aperture_volume(self.nodes+[block],sat)['passed']);self.assertTrue(any(not r['passed'] for r in audit.aperture_rays(np.concatenate([f for _,f in self.nodes+[block]]))))
        self.assertTrue(audit.aperture_volume(self.nodes,sat)['passed'])
    def test_off_ray_blocker_detected_by_volume(self):
        sat=audit.common.helper();block=('off_ray_blocker',audit.box([.07,-.12,.35],[.09,-.08,.37]));nodes=self.nodes+[block]
        self.assertTrue(all(r['passed'] for r in audit.aperture_rays(np.concatenate([f for _,f in nodes]))));self.assertFalse(audit.aperture_volume(nodes,sat)['passed'])
    def test_actual_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['leaf'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
