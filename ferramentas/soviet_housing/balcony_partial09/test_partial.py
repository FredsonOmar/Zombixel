"""Independent new opening/rail seating checks; old library and shell immutable."""
from pathlib import Path
import importlib.util
import json
import sys
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
UNIT=ROOT/'output/soviet-housing-video-exterior/review-65/balcony-partial09'
spec=importlib.util.spec_from_file_location('partial09_qa',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
BASELINE='--baseline' in sys.argv
MODEL=None if BASELINE else Path(sys.argv[1])


def triangles(doc,blob):
    result=[];todo=list(doc['scenes'][doc.get('scene',0)]['nodes'])
    while todo:
        n=doc['nodes'][todo.pop()];todo.extend(n.get('children',[]))
        if 'mesh' not in n:continue
        for p in doc['meshes'][n['mesh']]['primitives']:
            a=qa.values(doc,blob,p['attributes']['POSITION']);ix=qa.values(doc,blob,p['indices']).astype(int).reshape(-1,3)
            result.append(a[ix].astype(float)+np.asarray(n.get('translation',[0,0,0])))
    return np.concatenate(result)


def hits(tri,axis,u,v):
    other=[a for a in range(3) if a!=axis]
    a=tri[:,0];e=tri[:,1]-a;f=tri[:,2]-a;i,j=other
    det=e[:,i]*f[:,j]-e[:,j]*f[:,i];valid=abs(det)>1e-12
    a,e,f,det=a[valid],e[valid],f[valid],det[valid]
    du,dv=u-a[:,i],v-a[:,j]
    s=(du*f[:,j]-dv*f[:,i])/det;t=(e[:,i]*dv-e[:,j]*du)/det
    inside=(s>=-1e-8)&(t>=-1e-8)&(s+t<=1+1e-8)
    return (a[:,axis]+s*e[:,axis]+t*f[:,axis])[inside]


class PartialBalcony(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((UNIT/'claim.json').read_text())
        cls.path=cls.claim['source_model'] if BASELINE else MODEL
        cls.doc,cls.blob=qa.read(cls.path);cls.tri=triangles(cls.doc,cls.blob)

    def test_partial_cladding_open_gaps_and_positive_bars(self):
        # Front: the old full panel blocks these explicitly intended gaps.
        for x in (-.68,-.34,.10):self.assertEqual(len(hits(self.tri,2,x,.6)),0,x)
        self.assertGreater(len(hits(self.tri,2,.60,.6)),0)
        self.assertGreater(len(hits(self.tri,2,-.77,.6)),0)
        self.assertEqual(len(hits(self.tri,2,.60,1.8)),0)
        # Side left is open between bars; right panel is retained.
        side=hits(self.tri,0,.6,4.70)
        self.assertFalse(np.any(side<0))
        self.assertTrue(np.any(side>0))
        self.assertTrue(np.any(hits(self.tri,0,.6,4.79)<0))

    def test_bar_inventory_and_support_envelopes(self):
        names={n['name']:n for n in self.doc['nodes']}
        bars=[n for n in self.doc['nodes'] if n['name'].startswith('partial09_bar_')]
        self.assertEqual(len(bars),9)
        for n in bars:
            p=self.doc['meshes'][n['mesh']]['primitives'][0]
            a=qa.values(self.doc,self.blob,p['attributes']['POSITION'])
            self.assertAlmostEqual(float(a[:,1].min()),.18,places=5)
            self.assertAlmostEqual(float(a[:,1].max()),1.15,places=5)
            self.assertTrue(a[:,0].min()>=-1.13 and a[:,0].max()<=1.13)
            self.assertTrue(a[:,2].min()>=4.5 and a[:,2].max()<=5.36)

    def test_resources_materials_and_source_definitions_preserved(self):
        old,blob=qa.read(self.claim['source_model'])
        self.assertEqual(self.doc['materials'],old['materials'])
        self.assertEqual(self.doc['meshes'][:len(old['meshes'])],old['meshes'])
        self.assertEqual(self.blob[:len(blob)],blob)
        qa.resource_check(self.path)
        for p,h in self.claim['protected'].items():self.assertEqual(qa.sha(p),h,p)


if __name__=='__main__':
    suite=unittest.TestSuite([PartialBalcony('test_partial_cladding_open_gaps_and_positive_bars')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(PartialBalcony)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
