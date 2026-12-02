"""Behavior controls on current real pole, ceramic support and archived defects."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'output/rural-utility-pole/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current_geometry(self):self.assertTrue(audit.inspect(self.nodes)['passed'])
    def test_archived_real_defects_remain_rejected(self):
        r=audit.inspect(audit.g.collect(ROOT/'output/rural-utility-pole/initial-checkpoint/raw-a.glb'))
        self.assertFalse(r['passed']);self.assertIn('Uncovered interface dark_stem_1 -> ceramic_1',r['errors'])
        self.assertTrue(any('ceramic_2 / square_timber_pole' in e for e in r['errors']))
    def test_all_eight_required_interface_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),8)
    def test_ceramic_raised_two_mm(self):
        nodes=[(n,f+[0,0,.002] if n=='ceramic_2' else f) for n,f in self.nodes]
        r=audit.inspect(nodes);self.assertFalse(r['passed']);self.assertIn('Uncovered interface dark_stem_2 -> ceramic_2',r['errors'])
    def test_ceramic_pushed_into_stem(self):
        nodes=[(n,f-[0,0,.002] if n=='ceramic_1' else f) for n,f in self.nodes]
        self.assertFalse(audit.inspect(nodes)['passed'])
    def test_whole_assembly_lifted_or_buried(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_missing_each_insulator(self):
        for i in (1,2,3):self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!='ceramic_'+str(i)])['passed'])
    def test_crossarm_strip_narrowing(self):
        nodes=[(n,f*np.array([.05,1,1]) if n=='crossarm' else f) for n,f in self.nodes]
        self.assertFalse(audit.inspect(nodes)['passed'])
    def test_real_stem_top_triangle_removed(self):
        by=dict(self.nodes);f=by['dark_stem_3'];_,normals,_=audit.MATH.data(f)
        index=int(np.flatnonzero(normals[:,2]>.999)[0]);by['dark_stem_3']=np.delete(f,index,axis=0)
        r=audit.check_interface('dark_stem_3','ceramic_3',2,1,by);self.assertFalse(r['passed'])
    def test_duplicate_nonconvex_piece_rejected_by_inventory(self):
        self.assertFalse(audit.inspect(self.nodes+[('duplicate',dict(self.nodes)['ceramic_1'].copy())])['passed'])
    def test_actual_ceramic_duplicate_coplanar_surface_detected(self):
        f=dict(self.nodes)['ceramic_1']
        self.assertGreater(audit.exterior_overlap(f,f.copy()),1e-8)

if __name__=='__main__':unittest.main(verbosity=2)
