"""Independent depth/passage, roof seating, preservation and resource acceptance."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/column-passage120'
BASELINE = '--baseline' in sys.argv
saved = sys.argv[:]
sys.argv = [sys.argv[0]]
try:
    audit = runpy.run_path(str(TOOLS / 'test_panel96.py'))['h']
finally:
    sys.argv = saved
read = runpy.run_path(str(TOOLS / 'build_bulb81.py'))['read']
values = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def records(doc, blob, mi, pi):
    primitive = doc['meshes'][mi]['primitives'][pi]
    idx = values(doc, blob, primitive['indices']).astype(int).reshape(-1, 3)
    return {key: values(doc, blob, index)[idx] for key, index in primitive['attributes'].items()}


class ColumnPassage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.original = read(cls.claim['source_model'])
        cls.path = Path(cls.claim['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_passagem_lateral.glb'
        cls.doc, cls.blob = read(cls.path)

    def test_depth_and_clear_passage_envelope(self):
        for mi, pi in [(29, 1), (3, 2)]:
            xyz = records(self.doc, self.blob, mi, pi)['POSITION']
            for part in (xyz[:28], xyz[28:]):
                self.assertAlmostEqual(float(np.ptp(part[:, :, 2])), .24, delta=1e-6)
                self.assertAlmostEqual(float(part[:, :, 2].max()), 5.68, delta=1e-6)
                self.assertAlmostEqual(float(part[:, :, 2].min() - 4.5), .94, delta=1e-6)
                self.assertGreater(float(part[:, :, 2].min() - 4.785), .65)
                self.assertGreater(float(part[:, :, 2].min() - 5.12), .31)
        support = records(self.doc, self.blob, 29, 1)['POSITION']
        self.assertEqual(float(support[:, :, 1].min()), 0)
        for half in (support[:28], support[28:]):
            self.assertAlmostEqual(float(np.ptp(half[:, :, 0])), .06, delta=1e-6)

    def test_depth_transform_and_unchanged_roof_fit(self):
        for group in self.claim['groups']:
            old = records(self.old, self.original, group['mesh'], group['primitive'])
            new = records(self.doc, self.blob, group['mesh'], group['primitive'])
            p = old['POSITION'].astype(float)
            z = 5.44 + (p[:, :, 2] - 5.06) * (.24 / .62)
            expected = p.copy()
            expected[:, :, 2] = z
            slope = .27 / 2.01
            if group['kind'] == 'support':
                ratio = p[:, :, 1] / (2.42 + slope * (p[:, :, 2] - 4.05))
                expected[:, :, 1] = ratio * (2.42 + slope * (z - 4.05))
                roof = 2.42 + slope * (new['POSITION'][:, :, 2] - 4.05)
                self.assertAlmostEqual(float(np.max(new['POSITION'][:, :, 1] - roof)), 0, delta=5e-7)
            else:
                expected[:, :, 1] += slope * (z - p[:, :, 2])
            np.testing.assert_allclose(new['POSITION'], expected.astype('<f4'), atol=5e-7, rtol=0)
            for key in old:
                if key not in ('POSITION', 'NORMAL', 'TANGENT'):
                    np.testing.assert_array_equal(old[key], new[key])

    def test_every_other_component_and_JSON_payload_exact(self):
        changed = {(29, 1), (3, 2)}
        restored = copy.deepcopy(self.doc)
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, primitive in enumerate(mesh['primitives']):
                if (mi, pi) in changed:
                    self.assertEqual(self.doc['meshes'][mi]['primitives'][pi]['material'], 1)
                    restored['meshes'][mi]['primitives'][pi] = copy.deepcopy(primitive)
                else:
                    self.assertEqual(self.doc['meshes'][mi]['primitives'][pi], primitive)
                    old = records(self.old, self.original, mi, pi)
                    new = records(self.doc, self.blob, mi, pi)
                    for key in old:
                        np.testing.assert_array_equal(old[key], new[key])
        restored['nodes'][0]['extras'].pop('column_passage120')
        restored['accessors'] = restored['accessors'][:len(self.old['accessors'])]
        restored['bufferViews'] = restored['bufferViews'][:len(self.old['bufferViews'])]
        restored['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(restored, self.old)
        self.assertEqual(self.blob[:len(self.original)], self.original)

    def test_resources_geometry_and_tangent_basis(self):
        check = audit.Audit(self.path)
        self.assertEqual(check.run()['errors'], [])
        self.assertEqual(check.stats['triangles'], 104564)
        self.assertEqual(check.stats['degenerate_triangles'], 0)
        self.assertTrue(audit.audit_tangent_basis(check)['passed'])

    def test_source_actor_STOP_protected_and_guards(self):
        self.assertEqual(sha(self.claim['source_model']), self.claim['source_sha256'])
        self.assertEqual(sha(self.claim['actor_capsule_source']), self.claim['actor_source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.claim['STOP_sha256'])
        source = Path(self.claim['actor_capsule_source']).read_text(encoding='utf-8')
        self.assertIn('capsule_shape.radius = 0.24', source)
        self.assertIn('capsule_shape.height = 0.8', source)
        for key in ('protected_models', 'protected_documents'):
            for path, digest in self.claim[key].items():
                self.assertEqual(sha(path), digest)
        builder = runpy.run_path(str(TOOLS / 'build_column_passage120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'foreign-column-passage'):
            with patch.dict(os.environ, {'COLUMN_PASSAGE120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    builder['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([ColumnPassage('test_depth_and_clear_passage_envelope')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(ColumnPassage)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
