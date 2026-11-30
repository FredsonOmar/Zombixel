"""Grouped scrap: true L notch, annular tube ends and independent ground checks."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/scrap-metal-pickup/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL);cls.by=dict(cls.nodes)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(sum(len(x) for x in r['datum'].values()),22)
    def test_mutation_controls(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['checks']),19)
    def test_each_part_required(self):
        for n,_ in self.nodes:self.assertFalse(audit.inspect([(k,f) for k,f in self.nodes if k!=n])['passed'])
    def test_each_part_raised_and_buried(self):
        for n,f in self.nodes:
            for dz in (.002,-.002):self.assertFalse(all(r['passed'] for r in audit.base_checks(n,f+[0,0,dz])))
    def test_nominal_surface_coverage_rejects_each_piece_translation(self):
        for n,f in self.nodes:self.assertFalse(audit.surfaces(n,f+[.002,0,0])['passed'])
    def test_concave_angle_notch_blocked_and_removed(self):
        f=np.concatenate([f for _,f in self.nodes]);block=audit.hose.box([-.10,.14,.01],[.12,.185,.05])
        self.assertTrue(all(r['passed'] for r in audit.notch_rays(f)));self.assertTrue(any(not r['passed'] for r in audit.notch_rays(np.concatenate([f,block]))));self.assertTrue(all(r['passed'] for r in audit.notch_rays(f)))
    def test_concave_angle_cannot_be_solid_aabb(self):
        self.assertFalse(audit.surfaces('angle',audit.hose.box([-.10,.13,0],[.12,.19,.05]))['passed'])
    def test_each_tube_end_cannot_be_capped(self):
        for x in (.07,.25):
            r=audit.tube_rays(np.concatenate([self.by['tube'],audit.end_disc(x)]));self.assertTrue(any(not row['passed'] for row in r if row['kind']=='lumen'))
    def test_inner_wall_required_and_winding_not_double_sided_render(self):
        f=self.by['tube'];n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);mid=f.mean(axis=1);rad=mid-[0,-.04,.020];rad[:,0]=0
        idx=np.flatnonzero(np.einsum('ij,ij->i',n,rad)<-1e-10);self.assertTrue(len(idx)>0)
        changed=f.copy();changed[idx[0]]=changed[idx[0],::-1];self.assertFalse(audit.surfaces('tube',changed)['passed']);self.assertFalse(audit.topology('tube',changed)['passed'])
    def test_duplicate_real_tube_triangle_rejected(self):
        f=self.by['tube'];self.assertFalse(audit.topology('tube',np.concatenate([f,f[:1]]))['passed'])
    def test_each_surface_triangle_removal_rejected(self):
        for n,f in self.nodes:self.assertFalse(audit.surfaces(n,f[1:])['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
