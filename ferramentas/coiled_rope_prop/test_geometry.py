"""One real solid-rope checkpoint must match its independent spiral contract."""
from pathlib import Path
import importlib.util,unittest,numpy as np
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'output/coiled-rope-prop/staging/final-b.glb'

class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('rope_geometry',Path(__file__).with_name('check_geometry.py'));cls.a=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.a)
        cls.nodes=cls.a.g.collect(MODEL);cls.faces=cls.nodes[0][1]
    def test_real_nominal_spiral_with_solid_ends(self):
        spec=importlib.util.spec_from_file_location('rope_geometry',Path(__file__).with_name('check_geometry.py'));a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
        r=a.inspect(a.g.collect(MODEL));self.assertTrue(r['passed'],r['errors']);self.assertEqual(r['topology']['euler'],2);self.assertEqual(r['nominal_match']['mapped_vertices'],2892)
    def test_negative_controls(self):
        r=self.a.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['checks']),12)
    def test_both_caps_solid_not_hose_annuli(self):
        rows=self.a.end_rays(self.faces);self.assertEqual(len(rows),6);self.assertTrue(all(r['passed'] for r in rows))
    def test_removing_each_end_detected(self):
        ids=self.a.match_indices(self.faces)
        for i in (0,240):
            cap=np.all((ids>=i*12)&(ids<(i+1)*12),axis=1);self.assertEqual(int(cap.sum()),10)
            changed=self.faces[~cap];self.assertFalse(self.a.topology(changed)['passed']);self.assertTrue(any(not r['passed'] for r in self.a.end_rays(changed) if r['end_ring']==i))
    def test_full_coil_inventory_required(self):
        self.assertFalse(self.a.inspect([])['passed']);self.assertFalse(self.a.inspect(self.nodes*2)['passed'])
    def test_winding_flip_not_hidden_by_double_sided_material(self):
        f=self.faces.copy();f[0]=f[0,::-1];self.assertFalse(self.a.nominal_match(f)['passed']);self.assertFalse(self.a.topology(f)['passed'])
    def test_duplicated_surface_rejected(self):
        f=np.concatenate([self.faces,self.faces[:1]]);self.assertFalse(self.a.topology(f)['passed']);self.assertFalse(self.a.nominal_match(f)['passed'])
    def test_removed_sidewall_rejected(self):
        self.assertFalse(self.a.topology(self.faces[1:])['passed']);self.assertFalse(self.a.nominal_match(self.faces[1:])['passed'])
    def test_raised_buried_datum(self):
        for dz in (.002,-.002):self.assertFalse(self.a.datum(self.faces+[0,0,dz])['passed'])
    def test_planar_twist_and_pitch_contract_not_only_bounds(self):
        f=self.faces.copy();f[0,0,0]+=.002;self.assertFalse(self.a.nominal_match(f)['passed'])
    def test_true_empty_center_and_interturn_rays(self):
        r=self.a.gap_rays(self.faces);self.assertEqual(len(r),62);self.assertTrue(all(v['passed'] for v in r))
if __name__=='__main__':unittest.main(verbosity=2)
