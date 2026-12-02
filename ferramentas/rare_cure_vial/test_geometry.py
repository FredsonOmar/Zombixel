"""Independent nominal surfaces and polygon contacts for the fictional vial."""
from pathlib import Path
import importlib.util,unittest
import numpy as np

def observer():
    p=Path(__file__).with_name('check_geometry.py');s=importlib.util.spec_from_file_location('vial_acceptance',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

class Observer(unittest.TestCase):
    def test_exact_nominal_fixture(self):
        p=Path(__file__).with_name('check_geometry.py');self.assertTrue(p.is_file(),'Independent vial observer not implemented')
        s=importlib.util.spec_from_file_location('vial_fixture_observer',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
        r=m.inspect(m.fixture());self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),2);self.assertEqual(len(r['datum']),25)

class ActualGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=observer();cls.nodes=cls.m.g.collect(Path(__file__).resolve().parents[2]/'output/rare-cure-vial/staging/final-b.glb')
    def test_current(self):
        r=self.m.inspect(self.nodes);self.assertTrue(r['passed'],r['errors']);self.assertEqual(len(r['interfaces']),2);self.assertEqual(len(r['datum']),25)
    def test_two_interfaces_four_mutations_each(self):
        r=self.m.controls(self.nodes);self.assertTrue(r['passed'],r);self.assertEqual(len(r['interfaces']),2);self.assertEqual(len(r['global']),4)
    def test_each_part_required(self):
        for name,_ in self.nodes:self.assertFalse(self.m.inspect([(n,f) for n,f in self.nodes if n!=name])['passed'])
    def test_actual_datum_raised_and_buried(self):
        for dz in (.002,-.002):self.assertFalse(self.m.inspect([(n,f+[0,0,dz]) for n,f in self.nodes])['passed'])
    def test_each_shell_missing_triangle_rejected(self):
        for name,f in self.nodes:self.assertFalse(self.m.shape(name,f[1:],self.m.common.helper())['passed'])
    def test_each_shell_reversed_triangle_rejected(self):
        for name,f in self.nodes:
            f=f.copy();f[0]=f[0,::-1];self.assertFalse(self.m.shape(name,f,self.m.common.helper())['passed'])
    def test_mounted_faces_reject_contributing_triangle_loss(self):
        by=dict(self.nodes);sat=self.m.common.helper()
        for a,b,axis,sign,target in self.m.relations():
            for name in (a,b):
                losses=[]
                for i in range(len(by[name])):
                    changed=dict(by);changed[name]=np.delete(by[name],i,axis=0);losses.append(not self.m.interface(a,b,axis,sign,target,changed,sat)['passed'])
                self.assertTrue(any(losses),(a,b,name))
    def test_cap_overhang_is_not_entire_underside_support(self):
        r=self.m.inspect(self.nodes);joint=next(p for p in r['interfaces'] if p['support']=='cap');caparea=24*.016**2*np.sin(2*np.pi/24)/2
        self.assertTrue(joint['passed']);self.assertLess(joint['nominal_area_m2'],caparea)
    def test_partial_disk_loss_remains_positive_but_fails(self):
        by=dict(self.nodes);by['cap']=by['cap']+[.010,0,0];a,b,axis,sign,target=self.m.relations()[1]
        r=self.m.interface(a,b,axis,sign,target,by,self.m.common.helper());self.assertFalse(r['passed']);self.assertGreater(r['covered_area_m2'],0);self.assertLess(r['covered_area_m2'],r['required_area_m2']-r['area_tolerance_m2'])
    def test_shoulder_height_not_only_bbox(self):
        by=dict(self.nodes);f=by['body_shoulder'].copy();mask=abs(f[:,:,2]-.054)<1e-5;f[:,:,2][mask]+=.002;self.assertFalse(self.m.shape('body_shoulder',f,self.m.common.helper())['passed'])
    def test_too_wide_neck_rejected(self):
        f=dict(self.nodes)['neck'].copy();f[:,:,:2]*=1.1;self.assertFalse(self.m.shape('neck',f,self.m.common.helper())['passed'])

if __name__=='__main__':unittest.main(verbosity=2)
