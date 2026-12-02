"""Independent removal/preservation and resource tests for detached front supports."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
T = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/detached-columns120'
BASELINE = '--baseline' in sys.argv
saved = sys.argv[:]
sys.argv = [sys.argv[0]]
try:
    h = runpy.run_path(str(T / 'test_panel96.py'))['h']
finally:
    sys.argv = saved
rd = runpy.run_path(str(T / 'build_bulb81.py'))['read']
v = runpy.run_path(str(T / 'build_patch127.py'))['values']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def corners(doc, blob, p):
    ix = v(doc, blob, p['indices']).astype(int).reshape(-1, 3)
    return {k: v(doc, blob, a)[ix] for k, a in p['attributes'].items()}


class DetachedColumns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.ob = rd(cls.c['source_model'])
        cls.path = Path(cls.c['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_colunas_sem_fechamento.glb'
        cls.doc, cls.blob = rd(cls.path)

    def test_no_bluegreen_side_wall_between_facade_and_front_support(self):
        a = corners(self.doc, self.blob, self.doc['meshes'][29]['primitives'][0])['POSITION']
        # Independent geometry criterion: the removed wall occupied Z4.5..5.34,
        # full height at either outside edge. Other entrances are outside X5.9..9.1.
        between = ((a[:, :, 0] >= 5.91) & (a[:, :, 0] <= 9.09) & (a[:, :, 1] <= 3.21) & (a[:, :, 2] >= 4.49) & (a[:, :, 2] <= 5.341)).all(axis=1) & (a[:, :, 2].min(axis=1) < 5.3)
        self.assertEqual(int(between.sum()), 0, 'Side returns still bridge columns to facade')

    def test_every_unselected_triangle_all_attributes_exact(self):
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, p in enumerate(mesh['primitives']):
                before = corners(self.old, self.ob, p)
                after = corners(self.doc, self.blob, self.doc['meshes'][mi]['primitives'][pi])
                keep = np.ones(len(before['POSITION']), bool)
                if (mi, pi) == (29, 0):
                    keep[list(range(224, 252)) + list(range(280, 308))] = False
                for key in before:
                    np.testing.assert_array_equal(before[key][keep], after[key])

    def test_only_one_index_buffer_and_scoped_metadata_change(self):
        obj = copy.deepcopy(self.doc)
        obj['meshes'][29]['primitives'][0] = copy.deepcopy(self.old['meshes'][29]['primitives'][0])
        obj['nodes'][0]['extras'].pop('detached_columns120')
        obj['accessors'] = obj['accessors'][:len(self.old['accessors'])]
        obj['bufferViews'] = obj['bufferViews'][:len(self.old['bufferViews'])]
        obj['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(obj, self.old)
        self.assertEqual(self.blob[:len(self.ob)], self.ob)

    def test_resource_geometry_tangents_and_triangle_delta(self):
        a = h.Audit(self.path)
        self.assertEqual(a.run()['errors'], [])
        self.assertEqual(a.stats['degenerate_triangles'], 0)
        self.assertEqual(a.stats['triangles'], 104666)
        self.assertEqual(len(self.doc['meshes']), 134)
        self.assertTrue(h.audit_tangent_basis(a)['passed'])

    def test_source_STOP_models_and_saved_variants_preserved(self):
        self.assertEqual(sha(self.c['source_model']), self.c['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.c['STOP_sha256'])
        for group in ('protected_models', 'protected_documents'):
            for p, dig in self.c[group].items():
                self.assertEqual(sha(p), dig)

    def test_existing_or_foreign_output_rejected(self):
        mod = runpy.run_path(str(T / 'build_detached_columns120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'unowned-columns'):
            with patch.dict(os.environ, {'DETACHED_COLUMNS120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    mod['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([DetachedColumns('test_no_bluegreen_side_wall_between_facade_and_front_support')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(DetachedColumns)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
