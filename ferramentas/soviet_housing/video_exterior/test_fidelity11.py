"""Review11 exported seam/preservation checks, with current candidate routing."""
from collections import Counter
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

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-11'
BASE = OUT / 'baseline-review10'
BASELINE = '--baseline' in sys.argv
MODELS = ROOT / 'assets/environment_3d/soviet_housing' if BASELINE else OUT / 'candidate'
SEALS = {'primary_horizontal_panel_sealant', 'primary_vertical_panel_sealant'}
spec = importlib.util.spec_from_file_location('review11_prior_checks', Path(__file__).with_name('test_independent10.py'))
prior = importlib.util.module_from_spec(spec)
saved_argv = sys.argv[:]
try:
    sys.argv = [arg for arg in sys.argv if arg != '--baseline']
    spec.loader.exec_module(prior)
finally:
    sys.argv = saved_argv
h = prior.h
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

class Seams11(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = []
        for condition in ('conservado', 'envelhecido'):
            name = 'bloco_baixo_video_' + condition + '.glb'
            a = h.Audit(MODELS / name)
            b = h.Audit(BASE / 'assets/environment_3d/soviet_housing' / name)
            for audit in (a, b):
                report = audit.run()
                if report['errors']:
                    raise AssertionError(report['errors'])
            cls.items.append((condition, a, b))

    def test_seams_are_darker_finite_local_bands_not_window_rings(self):
        for condition, a, b in self.items:
            materials = {m['name']: m for m in a.doc['materials']}
            self.assertTrue(SEALS <= materials.keys())
            old = next(m for m in b.doc['materials'] if m['name'] == 'panel_joint')
            for name in SEALS:
                color = materials[name]['pbrMetallicRoughness']['baseColorFactor']
                before = old['pbrMetallicRoughness']['baseColorFactor']
                self.assertLess(sum(color[:3]), sum(before[:3]) * .93)
                self.assertGreaterEqual(materials[name]['pbrMetallicRoughness']['roughnessFactor'], .95)
                triangles = h.geometry(a, {name})
                self.assertTrue(triangles)
                self.assertTrue(all(2.90 <= p[0] <= 12.10 and .54 <= p[1] <= 14.06 and 4.49 <= p[2] <= 4.53 for t in triangles for p in t))
            # Sample the center of every original selected strip. A narrow seam
            # must remain continuous; ray tests here inspect sealant alone.
            joint = h.geometry(a, SEALS)
            selected = [c for c in a.doc['nodes'][0]['extras']['components'] if c['material'] in SEALS]
            self.assertEqual(len(selected), 32)
            for c in selected:
                x, y, z = c['center']
                horizontal = c['name'] == 'front_floor_joint'
                span = c['size'][0 if horizontal else 1]
                for fraction in (-.45, -.1, .24, .46):
                    point = (x + fraction*span if horizontal else x, y if horizontal else y + fraction*span, 4.60)
                    self.assertTrue(h.ray(point, (0, 0, -1), joint), (condition, c, fraction))

    def test_all_other_geometry_and_existing_materials_exact(self):
        for condition, a, b in self.items:
            names_a = {m['name'] for m in a.doc['meshes']}
            names_b = {m['name'] for m in b.doc['meshes']}
            self.assertEqual(names_a - names_b, SEALS)
            self.assertFalse(names_b - names_a)
            for name in names_b - {'panel_joint'}:
                self.assertEqual(h.shape(a, name), h.shape(b, name), (condition, name))
            old = {m['name']: m for m in b.doc['materials']}
            now = {m['name']: m for m in a.doc['materials']}
            self.assertEqual({n: now[n] for n in old}, old)
            before = Counter(h.geometry(b, {'panel_joint'}))
            after = Counter(h.geometry(a, {'panel_joint'}))
            self.assertFalse(after - before, 'An untouched joint gained or changed triangles')
            selected = [c for c in a.doc['nodes'][0]['extras']['components'] if c['material'] in SEALS]
            # A broad region also contains tiny end faces of neighboring strips.
            # Match removed triangles to the actual selected old box envelopes.
            for tri in before - after:
                self.assertTrue(any(all(all(abs(p[i]-c['center'][i]) <= c['size'][i]/2+1e-6 for i in range(3)) for p in tri) for c in selected), (condition, tri))
            # profile(): three ring gaps * four quad sides * two triangles,
            # plus two triangulated rectangle caps (four triangles).
            self.assertEqual(sum((before-after).values()), len(selected)*(3*4*2+4))

    def test_all_thirty_image_payloads_are_identical_and_decodable(self):
        for condition, a, b in self.items:
            self.assertEqual(len(a.doc['images']), 30)
            for old, now in zip(b.doc['images'], a.doc['images']):
                before = bytes(b.view(old['bufferView'])[0])
                after = bytes(a.view(now['bufferView'])[0])
                self.assertEqual(after, before, condition)
                with Image.open(io.BytesIO(after)) as im:
                    im.load()
            self.assertEqual(a.stats['degenerate_triangles'], 0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])

class Scope11(unittest.TestCase):
    def load(self):
        env = {k: v for k, v in os.environ.items() if k != 'HOUSING11_OUT'}
        env['HOUSING10_OUT'] = 'obsolete-must-not-be-used'
        with patch.dict(os.environ, env, clear=True):
            return runpy.run_path(str(Path(__file__).with_name('build.py')), run_name='review11_scope_probe')

    def test_default_current_output_and_claim(self):
        m = self.load()
        self.assertEqual(m['OUT'], OUT / 'candidate')
        original = Path.read_text
        def read(path, *args, **kwargs):
            if path == OUT / 'production-claim.json':
                return json.dumps({'owner': 'synthetic-foreign-owner'})
            return original(path, *args, **kwargs)
        with patch.object(Path, 'read_text', read):
            with self.assertRaisesRegex(RuntimeError, 'Review11 owner changed'):
                m['assert_owned']()

    def test_snapshot_owner_and_other_fourteen_assets(self):
        self.assertEqual(json.loads((OUT/'production-claim.json').read_text())['owner'], 'soviet-housing-conversation-video-exterior')
        snapshot = json.loads((BASE/'snapshot.json').read_text())
        self.assertEqual(len(snapshot), 69)
        for row in snapshot.values():
            self.assertEqual(sha(row['snapshot']), row['sha256'])
        protected = json.loads((OUT.parent/'protected-before.json').read_text())
        self.assertEqual(len(protected), 14)
        for p, expected in protected.items():
            self.assertEqual(sha(p), expected)

def suite():
    result = unittest.TestSuite()
    if BASELINE:
        result.addTest(Seams11('test_seams_are_darker_finite_local_bands_not_window_rings'))
        return result
    result.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Seams11))
    result.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope11))
    prior.MODELS = MODELS
    result.addTests(prior.suite())
    return result

if __name__ == '__main__':
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
