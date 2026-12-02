"""Review13 read-only comparison and inherited tests; no publication.

python -B ferramentas/soviet_housing/video_exterior/test_fidelity13.py --baseline
python -B ferramentas/soviet_housing/video_exterior/test_fidelity13.py
Baseline mode intentionally runs exactly one RED test, with the review12 GLBs
as both sides. Normal mode requires both review13 candidate GLBs.
"""
import hashlib
import importlib.util
import io
import sys
import unittest
import json
import os
import runpy
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-13'
BASE = OUT / 'baseline-review12/assets/environment_3d/soviet_housing'
BASELINE = '--baseline' in sys.argv
MODELS = BASE if BASELINE else OUT / 'candidate'

# Legacy imports may remove switches from argv. Never let them consume ours.
saved = sys.argv[:]
try:
    sys.argv = [sys.argv[0]]
    spec = importlib.util.spec_from_file_location('review13_prior10', Path(__file__).with_name('test_independent10.py'))
    prior = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prior)
finally:
    sys.argv = saved
h = prior.h

def digest(data):
    return hashlib.sha256(data).hexdigest()

def image_bytes(a, index):
    image = a.doc['images'][index]
    return bytes(a.view(image['bufferView'])[0])

def atlas_index(a):
    m = next(x for x in a.doc['materials'] if x['name'] == 'exposed_aggregate_facade')
    slot = m['pbrMetallicRoughness']['baseColorTexture']
    if slot.get('texCoord', 0) != 1:
        raise AssertionError('Facade atlas must use TEXCOORD_1')
    return a.doc['textures'][slot['index']]['source']

class Review13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = []
        for condition in ('conservado', 'envelhecido'):
            name = 'bloco_baixo_video_' + condition + '.glb'
            a, b = h.Audit(MODELS / name), h.Audit(BASE / name)
            for obj in (a, b):
                report = obj.run()
                if report['errors']:
                    raise AssertionError(report['errors'])
            print('INPUT', condition, str(a.path), 'sha256', digest(a.path.read_bytes()), 'BASE', digest(b.path.read_bytes()), flush=True)
            cls.items.append((condition, a, b))

    def test_new_atlas_treatment(self):
        # Pixel-level sensitivity, not an aesthetic judgment. Comparison against
        # itself deliberately fails; mere JPEG/PNG re-encoding cannot pass.
        for condition, a, b in self.items:
            with Image.open(io.BytesIO(image_bytes(a, atlas_index(a)))) as im:
                now = np.asarray(im.convert('RGB'))
            with Image.open(io.BytesIO(image_bytes(b, atlas_index(b)))) as im:
                before = np.asarray(im.convert('RGB'))
            self.assertEqual(now.shape, before.shape)
            changed = np.any(now != before, axis=2)
            count = int(changed.sum())
            print('ATLAS_PIXELS', condition, 'changed', count, 'of', changed.size, flush=True)
            self.assertGreater(count, 0, (condition, 'no new treatment pixels'))
            if not BASELINE:
                from patch_finish13 import apply_wall_repairs
                expected=np.asarray(apply_wall_repairs(Image.fromarray(before,'RGB'),condition=='envelhecido'))
                self.assertTrue(np.array_equal(now,expected),'Actual exported atlas differs from isolated local-patch treatment')
                self.assertLess(count,changed.size*.005,'Changed region must stay local, not a global recolor')

    def test_geometry_attributes_materials_and_images(self):
        for condition, a, b in self.items:
            for key in ('nodes', 'meshes', 'scenes', 'scene', 'textures', 'samplers'):
                self.assertEqual(a.doc.get(key), b.doc.get(key), (condition, key))
            self.assertEqual(len(a.doc['accessors']), len(b.doc['accessors']))
            for i, (x, y) in enumerate(zip(a.doc['accessors'], b.doc['accessors'])):
                self.assertEqual({k:v for k,v in x.items() if k not in ('bufferView','byteOffset')},
                                 {k:v for k,v in y.items() if k not in ('bufferView','byteOffset')}, (condition, i))
                self.assertEqual(a.accessor(i)[1], b.accessor(i)[1], (condition, 'accessor', i))
            self.assertEqual(len(a.doc['materials']), len(b.doc['materials']))
            for x, y in zip(a.doc['materials'], b.doc['materials']):
                # Metadata describing the newly authored finish may change, but
                # every actual render property and slot must remain identical.
                if x.get('name') == 'exposed_aggregate_facade' and y.get('name') == x.get('name'):
                    x = {k:v for k,v in x.items() if k != 'extras'}
                    y = {k:v for k,v in y.items() if k != 'extras'}
                self.assertEqual(x, y, (condition, x.get('name')))
            self.assertEqual(len(a.doc['images']), 30)
            self.assertEqual(len(b.doc['images']), 30)
            target = atlas_index(a)
            self.assertEqual(target, atlas_index(b))
            changed = [i for i in range(30) if image_bytes(a, i) != image_bytes(b, i)]
            self.assertEqual(changed, [target], (condition, 'changed images'))
            print('IMAGES', condition, 'unchanged', 30-len(changed), 'changed atlas', target, flush=True)
            for i in range(30):
                with Image.open(io.BytesIO(image_bytes(a, i))) as im:
                    im.load()
            self.assertEqual(a.stats['degenerate_triangles'], 0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])

class Scope13(unittest.TestCase):
    def test_default_override_and_foreign_owner(self):
        destination=OUT/'scope-probe-no-write'
        env={k:v for k,v in os.environ.items() if k!='HOUSING13_OUT'}
        env['HOUSING12_OUT']='obsolete-output-must-not-be-used'
        builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope13')
        self.assertEqual(module['OUT'],OUT/'candidate')
        env['HOUSING13_OUT']=str(destination)
        with patch.dict(os.environ,env,clear=True):override=runpy.run_path(str(builder),run_name='scope13_override')
        self.assertEqual(override['OUT'],destination);self.assertFalse(destination.exists())
        original=Path.read_text
        def read(path,*args,**kwargs):
            if path==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign-owner'})
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review13 owner changed'):module['assert_owned']()

    def test_snapshot_and_fourteen_protected_models(self):
        snapshot=json.loads((OUT/'baseline-review12/snapshot.json').read_text())
        self.assertEqual(len(snapshot),93)
        for row in snapshot.values():self.assertEqual(digest(Path(row['snapshot']).read_bytes()),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for path,value in protected.items():self.assertEqual(digest(Path(path).read_bytes()),value)

def suite():
    if BASELINE:
        return unittest.TestSuite([Review13('test_new_atlas_treatment')])
    prior.MODELS = MODELS
    tests = unittest.TestSuite()
    tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Review13))
    tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope13))
    tests.addTests(prior.suite())
    return tests

if __name__ == '__main__':
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
