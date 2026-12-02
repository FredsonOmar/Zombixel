"""Independent plaque absence, cabinet placement and exact preservation checks."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-box-lower120'
BASELINE = '--baseline' in sys.argv
saved = sys.argv[:]
sys.argv = [sys.argv[0]]
try:
    audit = runpy.run_path(str(TOOLS / 'test_panel96.py'))['h']
finally:
    sys.argv = saved
read = runpy.run_path(str(TOOLS / 'build_bulb81.py'))['read']
values = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def records(d, b, mi, pi):
    p = d['meshes'][mi]['primitives'][pi]
    ix = values(d, b, p['indices']).astype(int).reshape(-1, 3)
    return {key: values(d, b, index)[ix] for key, index in p['attributes'].items()}


class EntryBoxLower(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.original = read(cls.c['source_model'])
        cls.path = Path(cls.c['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_caixa_baixa_sem_placa.glb'
        cls.doc, cls.blob = read(cls.path)

    def test_marked_plaque_absent(self):
        xyz = records(self.doc, self.blob, 13, 0)['POSITION']
        mask = ((xyz[:, :, 0] > 8.31) & (xyz[:, :, 0] < 8.65) & (xyz[:, :, 1] > 2.24) & (xyz[:, :, 1] < 2.44) & (xyz[:, :, 2] > 4.49) & (xyz[:, :, 2] < 4.54)).all(1)
        self.assertEqual(int(mask.sum()), 0)

    def test_cabinet_lowered_complete_rigid_assembly(self):
        body = records(self.doc, self.blob, 46, 0)['POSITION']
        self.assertAlmostEqual(float(body[:, :, 1].min()), 1.0, delta=1e-7)
        self.assertAlmostEqual(float(body[:, :, 1].max()), 2.08, delta=3e-7)
        self.assertAlmostEqual(float(body[:, :, 2].min()), 4.495, delta=3e-7)
        self.assertLess(float(body[:, :, 2].min()), 4.5)
        self.assertEqual(len(self.c['box_meshes']), 64)
        for mi in self.c['box_meshes']:
            for pi, p in enumerate(self.old['meshes'][mi]['primitives']):
                a = records(self.old, self.original, mi, pi)
                z = records(self.doc, self.blob, mi, pi)
                expected = a['POSITION'].copy()
                expected[:, :, 1] = (expected[:, :, 1].astype(float) - .5).astype('<f4')
                np.testing.assert_array_equal(z['POSITION'], expected)
                for key in a:
                    if key != 'POSITION':
                        np.testing.assert_array_equal(a[key], z[key])
                self.assertEqual(p['material'], self.doc['meshes'][mi]['primitives'][pi]['material'])
        # At the cabinet's outer wallmount region the entire canopy underside is higher.
        slab = records(self.doc, self.blob, 16, 0)['POSITION'][560:584]
        self.assertGreater(float(slab[:, :, 1].min() - body[:, :, 1].max()), .30)

    def test_all_other_corners_and_original_JSON_binary_exact(self):
        restored = copy.deepcopy(self.doc)
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, p in enumerate(mesh['primitives']):
                if mi in self.c['box_meshes']:
                    restored['meshes'][mi]['primitives'][pi] = copy.deepcopy(p)
                    continue
                a = records(self.old, self.original, mi, pi)
                z = records(self.doc, self.blob, mi, pi)
                keep = np.ones(len(a['POSITION']), bool)
                if (mi, pi) == (13, 0):
                    keep[self.c['drop'][0]['ids']] = False
                    restored['meshes'][mi]['primitives'][pi] = copy.deepcopy(p)
                for key in a:
                    np.testing.assert_array_equal(a[key][keep], z[key])
        restored['nodes'][0]['extras'].pop('entry_box_lower120')
        restored['accessors'] = restored['accessors'][:len(self.old['accessors'])]
        restored['bufferViews'] = restored['bufferViews'][:len(self.old['bufferViews'])]
        restored['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(restored, self.old)
        self.assertEqual(self.blob[:len(self.original)], self.original)

    def test_geometry_resources_and_tangent_basis(self):
        a = audit.Audit(self.path)
        self.assertEqual(a.run()['errors'], [])
        self.assertEqual(a.stats['triangles'], 104536)
        self.assertEqual(a.stats['degenerate_triangles'], 0)
        self.assertTrue(audit.audit_tangent_basis(a)['passed'])

    def test_protected_source_STOP_and_guards(self):
        self.assertEqual(sha(self.c['source_model']), self.c['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.c['STOP_sha256'])
        for key in ('protected_models', 'protected_documents'):
            for path, digest in self.c[key].items():
                self.assertEqual(sha(path), digest)
        mod = runpy.run_path(str(TOOLS / 'build_entry_box_lower120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'foreign-box-lower'):
            with patch.dict(os.environ, {'ENTRY_BOX_LOWER120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    mod['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([EntryBoxLower('test_marked_plaque_absent'), EntryBoxLower('test_cabinet_lowered_complete_rigid_assembly')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(EntryBoxLower)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
