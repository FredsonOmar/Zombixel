"""Independent flat planes, support contact and unrelated preservation."""
from pathlib import Path
import importlib.util
import hashlib
import json
import sys
import unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT/'output/soviet-housing-video-exterior/review-65/canopy-flat07'
spec=importlib.util.spec_from_file_location('qa_flat07',ROOT/'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)
BASELINE='--baseline' in sys.argv
MODEL=None if BASELINE else Path(sys.argv[1])
CHANGED={'entry_primary_canopy_top_finish75','entry_group_16_0','entry_group_2_0','entry_group_3_2','entry_group_29_1','entry_primary_lamp81_bulb','entry_primary_lamp81_mount','entry_primary_lamp81_socket'}|{'entry_visible_leaf77_tone_'+str(i) for i in range(5)}

class FlatCanopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim=json.loads((UNIT/'claim.json').read_text())
        cls.old,cls.original=qa.read(cls.claim['source_model'])
        cls.path=cls.claim['source_model'] if BASELINE else MODEL
        cls.doc,cls.blob=qa.read(cls.path)
        cls.nodes={n['name']:n for n in cls.doc['nodes']}

    def xyz(self,name):
        n=self.nodes[name]
        return np.concatenate([qa.values(self.doc,self.blob,p['attributes']['POSITION']) for p in self.doc['meshes'][n['mesh']]['primitives']]).astype(float)+n.get('translation',[0,0,0])

    def test_roof_top_horizontal(self):
        a=self.xyz('entry_primary_canopy_top_finish75')
        self.assertLess(np.ptp(a[:,1]),2e-6)
        self.assertTrue(np.allclose(a[:,1],2.53,atol=2e-6,rtol=0))
        a=self.xyz('entry_group_16_0')
        self.assertTrue(np.all(np.minimum(abs(a[:,1]-2.42),abs(a[:,1]-2.53))<2e-6))

    def test_support_contact_and_ground(self):
        a=self.xyz('entry_group_29_1')
        self.assertAlmostEqual(a[:,1].min(),0,places=6)
        self.assertAlmostEqual(a[:,1].max(),2.42,places=5)
        self.assertAlmostEqual(self.xyz('entry_group_3_2')[:,1].max(),2.42,places=5)

    def test_decor_seated_on_flat_roof(self):
        for i in range(5):
            a=self.xyz('entry_visible_leaf77_tone_'+str(i))
            self.assertGreaterEqual(a[:,1].min(),2.529)
            self.assertLessEqual(a[:,1].max(),2.54)

    def test_all_unrelated_exact(self):
        self.assertEqual(self.doc['materials'],self.old['materials'])
        self.assertEqual(self.doc['images'],self.old['images'])
        self.assertEqual(self.blob[:len(self.original)],self.original)
        self.assertEqual(self.doc['meshes'][:len(self.old['meshes'])],self.old['meshes'])
        self.assertEqual(len(self.doc['nodes']),len(self.old['nodes']))
        for a,b in zip(self.old['nodes'],self.doc['nodes']):
            if a['name'] not in CHANGED:self.assertEqual(a,b,a['name'])
            else:
                normalized=dict(b);normalized['mesh']=a['mesh'];self.assertEqual(a,normalized)
                for op,np_ in zip(self.old['meshes'][a['mesh']]['primitives'],self.doc['meshes'][b['mesh']]['primitives']):
                    self.assertEqual(op['material'],np_['material'])
                    self.assertEqual(op['indices'],np_['indices'])
                    self.assertEqual(op['attributes']['TEXCOORD_0'],np_['attributes']['TEXCOORD_0'])
                    pa=qa.values(self.old,self.original,op['attributes']['POSITION'])
                    pb=qa.values(self.doc,self.blob,np_['attributes']['POSITION'])
                    self.assertTrue(np.array_equal(pa[:,[0,2]],pb[:,[0,2]]),a['name'])

    def test_resources_and_protections(self):
        qa.resource_check(self.path)
        for p,h in self.claim['protected'].items():self.assertEqual(hashlib.sha256(Path(p).read_bytes()).hexdigest(),h,p)

if __name__=='__main__':
    suite=unittest.TestSuite([FlatCanopy('test_roof_top_horizontal')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(FlatCanopy)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
