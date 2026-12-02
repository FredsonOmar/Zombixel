"""Independent centre-plane, restored wing slope and preservation checks."""
from pathlib import Path
import importlib.util
import json
import sys
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/canopy-wings08'
spec=importlib.util.spec_from_file_location('wings08_qa',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
BASELINE='--baseline' in sys.argv
MODEL=None if BASELINE else Path(sys.argv[1])
ALLOWED={'entry_primary_canopy_top_finish75','entry_group_16_0','entry_group_2_0'}


def triangles(doc,blob,name):
    node=next(n for n in doc['nodes'] if n['name']==name)
    result=[]
    for p in doc['meshes'][node['mesh']]['primitives']:
        a=qa.values(doc,blob,p['attributes']['POSITION'])
        ix=qa.values(doc,blob,p['indices']).astype(int).reshape(-1,3)
        result.append(a[ix].astype(float)+np.asarray(node.get('translation',[0,0,0])))
    return np.concatenate(result)


def surface_y(tri,x,z):
    a=tri[:,0];u=tri[:,1]-a;v=tri[:,2]-a
    det=u[:,0]*v[:,2]-u[:,2]*v[:,0];ok=abs(det)>1e-12
    a,u,v,det=a[ok],u[ok],v[ok],det[ok]
    dx,dz=x-a[:,0],z-a[:,2]
    s=(dx*v[:,2]-dz*v[:,0])/det;t=(u[:,0]*dz-u[:,2]*dx)/det
    inside=(s>=-1e-6)&(t>=-1e-6)&(s+t<=1+1e-6)
    hits=(a[:,1]+s*u[:,1]+t*v[:,1])[inside]
    assert len(hits)>0,(x,z)
    return float(hits.max())


class WingCorrection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((UNIT/'claim.json').read_text())
        cls.old,cls.original=qa.read(cls.claim['source_model'])
        cls.path=cls.claim['source_model'] if BASELINE else MODEL
        cls.doc,cls.blob=qa.read(cls.path)
        cls.roof=triangles(cls.doc,cls.blob,'entry_primary_canopy_top_finish75')

    def test_wings_slope_restored_but_no_longitudinal_rise(self):
        prior,prior_blob=qa.read(self.claim['previous_slope_reference'])
        original=triangles(prior,prior_blob,'entry_primary_canopy_top_finish75')
        for side in (-1,1):
            for x,z in ((1.8,4.58),(1.8,4.85),(2.0,4.58),(2.0,4.70)):
                expected=2.53-.12*(x-1.61)/.69
                self.assertAlmostEqual(surface_y(self.roof,side*x,z),expected,places=5)
                self.assertAlmostEqual(surface_y(original,side*x,z)-.25*(z-4.05)/2.01,expected,places=5)
            self.assertLess(surface_y(self.roof,side*2.0,4.58),surface_y(self.roof,side*1.8,4.58)-.03)
            self.assertAlmostEqual(surface_y(self.roof,side*1.8,4.58),surface_y(self.roof,side*1.8,4.85),places=5)

    def test_centre_horizontal_and_interfaces_continuous(self):
        for x in (-1.5,0,1.5):
            for z in (4.1,4.8,5.9):self.assertAlmostEqual(surface_y(self.roof,x,z),2.53,places=5)
        for side in (-1,1):
            for x in (1.6099,1.6101):
                expected=2.53-max(0,x-1.61)*.12/.69
                self.assertAlmostEqual(surface_y(self.roof,side*x,4.8),expected,places=5)

    def test_unrelated_exact_and_footprint_retained(self):
        self.assertEqual(self.doc['materials'],self.old['materials'])
        self.assertEqual(self.doc['images'],self.old['images'])
        self.assertEqual(self.doc['textures'],self.old['textures'])
        self.assertEqual(self.doc['nodes'].__len__(),len(self.old['nodes']))
        self.assertEqual(self.doc['meshes'][:len(self.old['meshes'])],self.old['meshes'])
        self.assertEqual(self.blob[:len(self.original)],self.original)
        for a,b in zip(self.old['nodes'],self.doc['nodes']):
            if a['name'] not in ALLOWED:self.assertEqual(a,b,a['name'])
            else:
                normalized=dict(b);normalized['mesh']=a['mesh'];self.assertEqual(a,normalized)
                old_tri=triangles(self.old,self.original,a['name'])
                new_tri=triangles(self.doc,self.blob,a['name'])
                self.assertTrue(np.array_equal(old_tri.min((0,1))[[0,2]],new_tri.min((0,1))[[0,2]]))
                self.assertTrue(np.array_equal(old_tri.max((0,1))[[0,2]],new_tri.max((0,1))[[0,2]]))

    def test_resource_and_protected_inputs(self):
        qa.resource_check(self.path)
        for path,h in self.claim['protected'].items():self.assertEqual(qa.sha(path),h,path)


if __name__=='__main__':
    suite=unittest.TestSuite([WingCorrection('test_wings_slope_restored_but_no_longitudinal_rise')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(WingCorrection)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
