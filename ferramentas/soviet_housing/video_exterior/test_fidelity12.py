"""Material-only review12; no previous candidate may stand in for the current GLB."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-12'
BASE=OUT/'baseline-review11'
BASELINE='--baseline' in sys.argv
MODELS=ROOT/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
SPEC=importlib.util.spec_from_file_location('review12_helpers',Path(__file__).with_name('test_independent10.py'))
prior=importlib.util.module_from_spec(SPEC)
saved=sys.argv[:]
try:
    sys.argv=[v for v in sys.argv if v!='--baseline'];SPEC.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
TARGETS={'primary_window_glazing_0','primary_window_glazing_1'}

class Glass12(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb'
            a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for audit in (a,b):
                report=audit.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b))

    def test_primary_glass_factors_darker_with_stronger_coverage(self):
        for condition,a,b in self.items:
            now={m['name']:m for m in a.doc['materials']};old={m['name']:m for m in b.doc['materials']}
            for name in TARGETS:
                p=now[name]['pbrMetallicRoughness'];q=old[name]['pbrMetallicRoughness']
                self.assertLess(sum(p['baseColorFactor'][:3]),sum(q['baseColorFactor'][:3])*.45)
                self.assertGreater(p['baseColorFactor'][3],.60)
                self.assertLessEqual(p['roughnessFactor'],.20)
                self.assertEqual(p['metallicFactor'],0)
                self.assertEqual(now[name]['alphaMode'],'BLEND')
                self.assertNotIn('baseColorTexture',p)

    def test_all_geometry_and_other_materials_exact(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['meshes'],b.doc['meshes'])
            self.assertEqual(a.doc['nodes'],b.doc['nodes'])
            for mesh in a.doc['meshes']:
                self.assertEqual(h.shape(a,mesh['name']),h.shape(b,mesh['name']))
                for prim in mesh['primitives']:
                    for attr,index in prim['attributes'].items():
                        self.assertEqual(a.accessor(index)[1],b.accessor(index)[1],(condition,mesh['name'],attr))
            self.assertEqual(a.buffers,b.buffers,'Material-only revision must preserve every binary buffer')
            old={m['name']:m for m in b.doc['materials']};now={m['name']:m for m in a.doc['materials']}
            self.assertEqual(now.keys(),old.keys())
            for name in old.keys()-TARGETS:self.assertEqual(now[name],old[name],name)
            for name in TARGETS:
                self.assertEqual({k:v for k,v in now[name].items() if k not in ('pbrMetallicRoughness','extras')},{k:v for k,v in old[name].items() if k not in ('pbrMetallicRoughness','extras')})

    def test_full_decode_and_tangent_basis(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),30)
            for image in a.doc['images']:
                with Image.open(io.BytesIO(bytes(a.view(image['bufferView'])[0]))) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])

class Scope12(unittest.TestCase):
    def test_default_output_and_foreign_current_owner(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING12_OUT'};env['HOUSING11_OUT']='obsolete-do-not-use'
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(Path(__file__).with_name('build.py')),run_name='scope12')
        self.assertEqual(module['OUT'],OUT/'candidate')
        original=Path.read_text
        def read(path,*args,**kwargs):
            if path==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign-owner'})
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review12 owner changed'):module['assert_owned']()

    def test_snapshots_and_other_models(self):
        self.assertEqual(json.loads((OUT/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),77)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)

def suite():
    if BASELINE:return unittest.TestSuite([Glass12('test_primary_glass_factors_darker_with_stronger_coverage')])
    result=unittest.TestSuite()
    result.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Glass12))
    result.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope12))
    prior.MODELS=MODELS;result.addTests(prior.suite())
    return result

if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
