"""Real sundial checks, preserving semantic marks and complete support targets."""
from pathlib import Path
import unittest
import numpy as np
import check_geometry as audit
MODEL=Path(__file__).resolve().parents[2]/'output/park-stone-sundial/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.nodes=audit.g.collect(MODEL)
    def test_current(self):
        r=audit.inspect(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),15);self.assertEqual(len(r['radial_markers']),12)
    def test_all_fifteen_interfaces_with_four_mutations(self):
        r=audit.controls(self.nodes);self.assertTrue(r['passed']);self.assertEqual(len(r['interfaces']),15)
    def test_each_missing_marker(self):
        for i in range(1,13):self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!=f'radial_marker_{i:02d}'])['passed'])
    def test_raised_or_buried_whole_assembly(self):
        for dz in (.002,-.002):self.assertFalse(audit.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_gnomon_detached(self):
        r=audit.inspect([(n,f+[0,0,.002] if n=='triangular_bronze_gnomon' else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Incomplete supported footprint triangular_bronze_gnomon -> circular_dial_plate',r['errors'])
    def test_dial_missing(self):self.assertFalse(audit.inspect([(n,f) for n,f in self.nodes if n!='circular_dial_plate'])['passed'])
    def test_marker_rotated_off_declared_radial_position(self):
        r=audit.inspect([(n,f+[.04,0,0] if n=='radial_marker_02' else f) for n,f in self.nodes]);self.assertFalse(r['passed']);self.assertIn('Wrong radial marker footprint/orientation',r['errors'])
    def test_actual_marker_base_triangle_removed_cannot_shrink_target(self):
        by=dict(self.nodes);sat=audit.common.helper();f=by['radial_marker_01'];_,n,_=sat.data(f);i=int(np.flatnonzero(n[:,2]<-.999)[0]);by['radial_marker_01']=np.delete(f,i,axis=0)
        self.assertFalse(audit.interface('radial_marker_01','circular_dial_plate',-1,.07*.028,by,sat)['passed'])
    def test_dial_bare_gap_blocker_detected(self):
        f=np.concatenate([f for _,f in self.nodes]);a=np.pi/12;x=.395*np.cos(a);y=.395*np.sin(a);self.assertAlmostEqual(max(audit.g.heights(f,x,y)),1.16,places=5)
        z=1.18;cap=np.array([[[x-.02,y-.02,z],[x+.02,y-.02,z],[x+.02,y+.02,z]],[[x-.02,y-.02,z],[x+.02,y+.02,z],[x-.02,y+.02,z]]]);self.assertGreater(max(audit.g.heights(np.concatenate([f,cap]),x,y)),1.17)
    def test_real_convex_disc_duplicate_detected(self):
        sat=audit.common.helper();r=sat.inspect(self.nodes+[('synthetic_duplicate',dict(self.nodes)['circular_dial_plate'].copy())]);self.assertFalse(r['passed']);self.assertTrue(r['positive_volume_pairs']);self.assertTrue(r['same_facing_coplanar_overlaps'])

if __name__=='__main__':unittest.main(verbosity=2)
