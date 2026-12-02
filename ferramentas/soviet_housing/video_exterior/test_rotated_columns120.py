"""Independent quarter-turn, canopy seating, exact preservation and resource checks."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
T = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/rotated-columns120'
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


def records(d, b, mi, pi):
    p = d['meshes'][mi]['primitives'][pi]
    ix = v(d, b, p['indices']).astype(int).reshape(-1, 3)
    return {k: v(d, b, a)[ix] for k, a in p['attributes'].items()}


class RotatedColumns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.ob = rd(cls.c['source_model'])
        cls.path = Path(cls.c['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_colunas_giradas.glb'
        cls.doc, cls.blob = rd(cls.path)

    def test_narrow_front_wide_side_and_clear_of_facade(self):
        data = records(self.doc, self.blob, 29, 0)['POSITION']
        for ids, cx in [(list(range(196, 224)), 6.23), (list(range(224, 252)), 8.77)]:
            xyz = data[ids]
            low, high = xyz.min((0, 1)), xyz.max((0, 1))
            self.assertAlmostEqual(float(high[0] - low[0]), .06, delta=1e-6, msg='Wide face still facing front')
            self.assertAlmostEqual(float(high[2] - low[2]), .62, delta=1e-6)
            self.assertAlmostEqual(float((high[0] + low[0]) / 2), cx, delta=1e-6)
            self.assertAlmostEqual(float(low[2]), 5.06, delta=1e-6)
            self.assertAlmostEqual(float(high[2]), 5.68, delta=1e-6)
            self.assertGreater(float(low[2]) - 4.5, .55)
            self.assertEqual(float(low[1]), 0.0)

    def test_transform_independently_matches_quarterturn_and_original_canopy_fit(self):
        count = 0
        for g in self.c['groups']:
            before = records(self.old, self.ob, g['mesh'], g['primitive'])
            after = records(self.doc, self.blob, g['mesh'], g['primitive'])
            ids = g['triangles']
            xyz = before['POSITION'][ids].astype(float)
            slope = .27 / 2.01
            rotation = np.array([[0, 0, g['turn']], [0, 1, 0], [-g['turn'], 0, 0]], float)
            unfolded = xyz.copy()
            if g['kind'] == 'rail':
                unfolded[:, :, 1] -= slope * (xyz[:, :, 2] - 4.05)
            else:
                unfolded[:, :, 1] /= 1 + slope * (xyz[:, :, 2] - 4.05) / 3.02
            center = np.array([g['cx'], 0, g['cz']])
            expected = (unfolded - center) @ rotation.T + center
            if g['kind'] == 'rail':
                expected[:, :, 1] += slope * (expected[:, :, 2] - 4.05)
            else:
                expected[:, :, 1] *= 1 + slope * (expected[:, :, 2] - 4.05) / 3.02
            np.testing.assert_allclose(after['POSITION'][ids], expected.astype('<f4'), atol=3e-7, rtol=0)
            for key in before:
                if key not in ('POSITION', 'NORMAL', 'TANGENT'):
                    np.testing.assert_array_equal(before[key][ids], after[key][ids])
            count += len(ids)
        self.assertEqual(count, 112)

    def test_top_plane_matches_unchanged_canopy_and_symmetry(self):
        side_arrays = []
        for g in self.c['groups']:
            xyz = records(self.doc, self.blob, g['mesh'], g['primitive'])['POSITION'][g['triangles']]
            if g['kind'] == 'front':
                nominal = xyz[:, :, 1] / (1 + (.27 / 2.01) * (xyz[:, :, 2] - 4.05) / 3.02)
                self.assertAlmostEqual(float(nominal.max()), 3.02, delta=6e-7)
            else:
                nominal = xyz[:, :, 1] - (.27 / 2.01) * (xyz[:, :, 2] - 4.05)
                self.assertAlmostEqual(float(nominal.max()), 3.02, delta=6e-7)
            side_arrays.append((g['kind'], g['side'], xyz))
        for kind in ('front', 'rail'):
            a = next(a for k, s, a in side_arrays if k == kind).copy()
            b = next(a for k, s, a in side_arrays if k == kind and s == 'right')
            a[:, :, 0] = 15 - a[:, :, 0]
            left = np.unique(a.reshape(-1, 3).astype(float), axis=0)
            right = np.unique(b.reshape(-1, 3).astype(float), axis=0)
            self.assertEqual(len(left), 16)
            self.assertEqual(len(right), 16)
            distance = np.max(np.abs(left[:, None, :] - right[None, :, :]), axis=2)
            self.assertTrue((distance.min(axis=0) < 1.3e-6).all())
            self.assertTrue((distance.min(axis=1) < 1.3e-6).all())

    def test_every_other_corner_and_original_JSON_binary_exact(self):
        selected = {}
        for g in self.c['groups']:
            selected.setdefault((g['mesh'], g['primitive']), []).extend(g['triangles'])
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, p in enumerate(mesh['primitives']):
                before = records(self.old, self.ob, mi, pi)
                after = records(self.doc, self.blob, mi, pi)
                keep = np.ones(len(before['POSITION']), bool)
                keep[selected.get((mi, pi), [])] = False
                for key in before:
                    np.testing.assert_array_equal(before[key][keep], after[key][keep])
        obj = copy.deepcopy(self.doc)
        for mi, pi in selected:
            obj['meshes'][mi]['primitives'][pi] = copy.deepcopy(self.old['meshes'][mi]['primitives'][pi])
        obj['nodes'][0]['extras'].pop('rotated_columns120')
        obj['accessors'] = obj['accessors'][:len(self.old['accessors'])]
        obj['bufferViews'] = obj['bufferViews'][:len(self.old['bufferViews'])]
        obj['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(obj, self.old)
        self.assertEqual(self.blob[:len(self.ob)], self.ob)

    def test_geometry_normals_tangents_and_resources(self):
        a = h.Audit(self.path)
        self.assertEqual(a.run()['errors'], [])
        self.assertEqual(a.stats['degenerate_triangles'], 0)
        self.assertEqual(a.stats['triangles'], 104564)
        self.assertTrue(h.audit_tangent_basis(a)['passed'])
        for g in self.c['groups']:
            r = records(self.doc, self.blob, g['mesh'], g['primitive'])
            a = r['POSITION'][g['triangles']].astype(float)
            normals = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
            normals /= np.linalg.norm(normals, axis=1)[:, None]
            np.testing.assert_allclose(r['NORMAL'][g['triangles']], np.repeat(normals[:, None, :], 3, axis=1), atol=2e-6, rtol=0)

    def test_source_STOP_models_and_guards(self):
        self.assertEqual(sha(self.c['source_model']), self.c['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.c['STOP_sha256'])
        for group in ('protected_models', 'protected_documents'):
            for p, dig in self.c[group].items():
                self.assertEqual(sha(p), dig)
        mod = runpy.run_path(str(T / 'build_rotated_columns120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'unowned-rotated-columns'):
            with patch.dict(os.environ, {'ROTATED_COLUMNS120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    mod['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([RotatedColumns('test_narrow_front_wide_side_and_clear_of_facade')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(RotatedColumns)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
