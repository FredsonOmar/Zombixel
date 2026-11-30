"""Static folded-open timber window: real candidate, sixteen interfaces and aperture controls."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/timber-open-window-insert/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),16);self.assertEqual(len(r['datum']),4);self.assertTrue(r['aperture_volume']['passed'])
    def test_sixteen_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['interfaces']),16)
    def test_missing_each_piece(self):
        for name,_ in self.nodes:self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'],name)
    def test_raised_and_buried_authoring_datum(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_spacer_requires_frame_and_leaf_patch(self):
        by=dict(self.nodes);sat=audit.common.helper()
        for s in ('left','right'):
            for level in ('lower','upper'):
                name=f'mount_{s}_{level}';changed=dict(by);changed[name]=by[name]+[0,-.002,0]
                self.assertFalse(audit.interface(name,'jamb_'+s,1,1,.06*.12,changed,sat)['passed'])
                self.assertFalse(audit.interface(name,'leaf_'+s,1,-1,.06*.12,changed,sat)['passed'])
    def test_each_interface_rejects_contributing_triangle_loss(self):
        sat=audit.common.helper();by=dict(self.nodes)
        for a,b,axis,sign,target in audit.relations():
            for name in (a,b):
                f=by[name];loses=[]
                for i in range(len(f)):
                    changed=dict(by);changed[name]=np.delete(f,i,axis=0)
                    loses.append(not audit.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(loses),(a,b,name))
    def test_partial_spacer_support_loss(self):
        by=dict(self.nodes);by['leaf_left']=by['leaf_left']+[-.02,0,0]
        p=audit.interface('mount_left_lower','leaf_left',1,-1,.06*.12,by,audit.common.helper())
        self.assertFalse(p['passed']);self.assertGreater(p['covered_area_m2'],0);self.assertLess(p['covered_area_m2'],p['required_area_m2']-p['area_tolerance_m2'])
    def test_aperture_blocker_and_removal(self):
        sat=audit.common.helper();self.assertTrue(audit.aperture_volume(self.nodes,sat)['passed'])
        blocker=('synthetic_aperture_blocker',audit.box([-.50,-.12,.20],[.50,-.08,1.50]))
        self.assertFalse(audit.aperture_volume(self.nodes+[blocker],sat)['passed'])
        rays=audit.aperture_rays(np.concatenate([f for _,f in self.nodes+[blocker]]));self.assertTrue(any(not r['passed'] for r in rays))
        self.assertTrue(audit.aperture_volume(self.nodes,sat)['passed'])
    def test_off_ray_aperture_blocker_requires_volume_observer(self):
        sat=audit.common.helper();blocker=('off_ray_blocker',audit.box([.07,-.12,.35],[.09,-.08,.37]));nodes=self.nodes+[blocker]
        self.assertTrue(all(r['passed'] for r in audit.aperture_rays(np.concatenate([f for _,f in nodes]))))
        self.assertFalse(audit.aperture_volume(nodes,sat)['passed'])
    def test_each_open_leaf_removed_same_positive_observer_rejects(self):
        for side in ('left','right'):
            f=np.concatenate([f for n,f in self.nodes if n!='leaf_'+side]);self.assertTrue(any(not r['passed'] for r in audit.leaf_rays(f)))
    def test_real_duplicate_rejected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('duplicate',dict(self.nodes)['leaf_left'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
