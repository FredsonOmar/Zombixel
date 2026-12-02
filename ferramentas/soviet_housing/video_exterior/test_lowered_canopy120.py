"""Independent height, preservation, resource and output-guard acceptance."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/lowered-canopy120'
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
    prim = doc['meshes'][mi]['primitives'][pi]
    idx = values(doc, blob, prim['indices']).astype(int).reshape(-1, 3)
    return {key: values(doc, blob, index)[idx] for key, index in prim['attributes'].items()}


class LoweredCanopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.original = read(cls.claim['source_model'])
        cls.path = Path(cls.claim['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_cobertura_baixa.glb'
        cls.doc, cls.blob = read(cls.path)

    def test_canopy_lowered_and_door_clearance(self):
        xyz = records(self.doc, self.blob, 48, 0)['POSITION']
        self.assertAlmostEqual(float(xyz[:, :, 1].max()), 2.78, delta=4e-7)
        old = records(self.old, self.original, 48, 0)['POSITION']
        np.testing.assert_array_equal(xyz[:, :, (0, 2)], old[:, :, (0, 2)])
        frame = records(self.doc, self.blob, 57, 0)['POSITION']
        self.assertEqual(float(frame[:, :, 1].min()), 0)
        self.assertAlmostEqual(float(frame[:, :, 1].max()), 2.102, delta=1e-7)
        slab = records(self.doc, self.blob, 16, 0)['POSITION'][560:584]
        self.assertGreater(float(slab[:, :, 1].min() - frame[:, :, 1].max()), .28)
        bulb = records(self.doc, self.blob, 45, 0)['POSITION']
        self.assertGreater(float(bulb[:, :, 1].min() - frame[:, :, 1].max()), .20)

    def test_declared_transforms_and_support_roof_contact(self):
        count = 0
        for group in self.claim['groups']:
            old = records(self.old, self.original, group['mesh'], group['primitive'])
            new = records(self.doc, self.blob, group['mesh'], group['primitive'])
            ids = group['triangles']
            p = old['POSITION'][ids].astype(float)
            expected = p.copy()
            if group['mode'] == 'shorten':
                roof = 3.02 + (.27 / 2.01) * (p[:, :, 2] - 4.05)
                expected[:, :, 1] = p[:, :, 1] - .60 * (p[:, :, 1] / roof)
                result = new['POSITION'][ids].astype(float)
                self.assertEqual(float(result[:, :, 1].min()), 0)
                roof_new = 2.42 + (.27 / 2.01) * (result[:, :, 2] - 4.05)
                self.assertAlmostEqual(float(np.max(result[:, :, 1] - roof_new)), 0, delta=4e-7)
                self.assertAlmostEqual(float(np.ptp(result[:, :, 0])), .06, delta=1e-6)
                self.assertAlmostEqual(float(np.ptp(result[:, :, 2])), .62, delta=1e-6)
                self.assertGreater(float(result[:, :, 2].min()), 5.05)
            else:
                expected[:, :, 1] -= .60
            np.testing.assert_allclose(new['POSITION'][ids], expected.astype('<f4'), atol=3e-7, rtol=0)
            for key in old:
                if key not in ('POSITION', 'NORMAL', 'TANGENT') or (group['mode'] != 'shorten' and key != 'POSITION'):
                    np.testing.assert_array_equal(old[key][ids], new[key][ids])
            count += len(ids)
        self.assertEqual(count, 2716)

    def test_all_unselected_corner_data_exact(self):
        selected = {}
        for group in self.claim['groups']:
            selected.setdefault((group['mesh'], group['primitive']), []).extend(group['triangles'])
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, primitive in enumerate(mesh['primitives']):
                old = records(self.old, self.original, mi, pi)
                new = records(self.doc, self.blob, mi, pi)
                mask = np.ones(len(old['POSITION']), bool)
                mask[selected.get((mi, pi), [])] = False
                for key in old:
                    np.testing.assert_array_equal(old[key][mask], new[key][mask])

    def test_JSON_resources_and_original_payload_exact(self):
        restored = copy.deepcopy(self.doc)
        for group in self.claim['groups']:
            mi, pi = group['mesh'], group['primitive']
            restored['meshes'][mi]['primitives'][pi] = copy.deepcopy(self.old['meshes'][mi]['primitives'][pi])
        restored['nodes'][0]['extras'].pop('lowered_canopy120')
        restored['accessors'] = restored['accessors'][:len(self.old['accessors'])]
        restored['bufferViews'] = restored['bufferViews'][:len(self.old['bufferViews'])]
        restored['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(restored, self.old)
        self.assertEqual(self.blob[:len(self.original)], self.original)

    def test_resources_geometry_and_tangent_basis(self):
        check = audit.Audit(self.path)
        self.assertEqual(check.run()['errors'], [])
        self.assertEqual(check.stats['degenerate_triangles'], 0)
        self.assertEqual(check.stats['triangles'], 104564)
        self.assertTrue(audit.audit_tangent_basis(check)['passed'])

    def test_protected_inputs_and_output_guards(self):
        self.assertEqual(sha(self.claim['source_model']), self.claim['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.claim['STOP_sha256'])
        for key in ('protected_models', 'protected_documents'):
            for path, digest in self.claim[key].items():
                self.assertEqual(sha(path), digest)
        builder = runpy.run_path(str(TOOLS / 'build_lowered_canopy120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'foreign-lowered-canopy'):
            with patch.dict(os.environ, {'LOWERED_CANOPY120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    builder['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([LoweredCanopy('test_canopy_lowered_and_door_clearance')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(LoweredCanopy)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
