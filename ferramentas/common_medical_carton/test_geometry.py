"""Independent carton observer: closed boxes and fixed mounting patches."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).with_name('check_geometry.py');spec=importlib.util.spec_from_file_location('carton_observer_fixture',path);cls.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.m);cls.nodes=cls.m.fixture()
    def test_complete_independent_nominal_fixture(self):
        path=Path(__file__).with_name('check_geometry.py');self.assertTrue(path.is_file(),'Independent carton observer is not implemented')
        spec=importlib.util.spec_from_file_location('carton_observer',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        nodes=m.fixture();r=m.inspect(nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),2);self.assertEqual(len(r['datum']),4)
    def test_fixture_mounting_mutations(self):
        r=self.m.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['interfaces']),2)
    def test_each_required_piece_cannot_be_omitted(self):
        for name,_ in self.nodes:self.assertFalse(self.m.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_each_mount_rejects_actual_contributing_triangle_loss(self):
        by=dict(self.nodes);sat=self.m.common.helper()
        for a,b,axis,sign,target in self.m.relations():
            for name in (a,b):
                losses=[]
                for i in range(len(by[name])):
                    changed=dict(by);changed[name]=np.delete(by[name],i,axis=0);losses.append(not self.m.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(losses),(a,b,name))
    def test_full_box_faces_not_only_aabb(self):
        sat=self.m.common.helper()
        for name,faces in self.nodes:
            self.assertFalse(self.m.shape(name,faces[1:],sat)['passed'])
            changed=faces.copy();changed[0]=changed[0,::-1];self.assertFalse(self.m.shape(name,changed,sat)['passed'])
    def test_body_datum_cannot_float_or_bury(self):
        for dz in (.002,-.002):self.assertFalse(self.m.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_partial_mounting_loss_is_nonzero_but_incomplete(self):
        by=dict(self.nodes);by['top_flap']=by['top_flap']+[.010,0,0]
        r=self.m.interface('top_flap','body',2,-1,.116*.043,by,self.m.common.helper());self.assertFalse(r['passed']);self.assertGreater(r['covered_area_m2'],0);self.assertLess(r['covered_area_m2'],r['required_area_m2']-r['area_tolerance_m2'])

class ActualGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(__file__).with_name('check_geometry.py');spec=importlib.util.spec_from_file_location('carton_actual_observer',path);cls.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.m)
        cls.nodes=cls.m.g.collect(ROOT/'output/common-medical-carton/staging/final-b.glb')
    def test_current_export(self):
        r=self.m.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),2);self.assertEqual(len(r['datum']),4);self.assertEqual(len(r['body_rays']),9)
    def test_actual_mounting_mutations(self):
        r=self.m.controls(self.nodes);self.assertTrue(r['passed'],r)
    def test_each_exported_piece_required(self):
        for name,_ in self.nodes:self.assertFalse(self.m.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_actual_mounts_reject_triangle_loss(self):
        by=dict(self.nodes);sat=self.m.common.helper()
        for a,b,axis,sign,target in self.m.relations():
            for name in (a,b):
                losses=[]
                for i in range(len(by[name])):
                    changed=dict(by);changed[name]=np.delete(by[name],i,axis=0);losses.append(not self.m.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(losses),(a,b,name))
    def test_actual_box_missing_or_reversed_surface(self):
        for name,faces in self.nodes:
            self.assertFalse(self.m.shape(name,faces[1:],self.m.common.helper())['passed'])
            f=faces.copy();f[0]=f[0,::-1];self.assertFalse(self.m.shape(name,f,self.m.common.helper())['passed'])
    def test_actual_raised_and_buried(self):
        for dz in (.002,-.002):self.assertFalse(self.m.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
