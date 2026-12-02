"""Material assignment, complete corner preservation and resource acceptance."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/column-canopy-color120'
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


class ColumnColor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.original = read(cls.claim['source_model'])
        cls.path = Path(cls.claim['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_colunas_cinzas.glb'
        cls.doc, cls.blob = read(cls.path)

    def test_columns_share_exact_canopy_material(self):
        material = self.doc['meshes'][16]['primitives'][0]['material']
        self.assertEqual(self.doc['materials'][material]['name'], 'exposed_concrete')
        for mi in (29, 3):
            new_pi = len(self.old['meshes'][mi]['primitives'])
            self.assertGreater(len(self.doc['meshes'][mi]['primitives']), new_pi, 'Column material split not applied')
            self.assertEqual(self.doc['meshes'][mi]['primitives'][new_pi]['material'], material)

    def test_selected_and_retained_triangle_indices_exact(self):
        selected = {}
        for group in self.claim['groups']:
            selected.setdefault((group['mesh'], group['primitive']), []).extend(group['triangles'])
        total = 0
        for (mi, pi), ids in selected.items():
            old = self.old['meshes'][mi]['primitives'][pi]
            new = self.doc['meshes'][mi]['primitives'][pi]
            recolored = self.doc['meshes'][mi]['primitives'][len(self.old['meshes'][mi]['primitives'])]
            indices = values(self.old, self.original, old['indices']).reshape(-1, 3)
            mask = np.zeros(len(indices), bool)
            mask[ids] = True
            np.testing.assert_array_equal(values(self.doc, self.blob, new['indices']).reshape(-1, 3), indices[~mask])
            np.testing.assert_array_equal(values(self.doc, self.blob, recolored['indices']).reshape(-1, 3), indices[mask])
            self.assertEqual(new['material'], old['material'])
            self.assertEqual(new['attributes'], old['attributes'])
            self.assertEqual(recolored['attributes'], old['attributes'])
            total += int(mask.sum())
        self.assertEqual(total, 112)

    def test_every_original_attribute_and_payload_preserved(self):
        self.assertEqual(self.blob[:len(self.original)], self.original)
        restored = copy.deepcopy(self.doc)
        for mi in (29, 3):
            restored['meshes'][mi]['primitives'] = copy.deepcopy(self.old['meshes'][mi]['primitives'])
        restored['nodes'][0]['extras'].pop('column_canopy_color120')
        restored['accessors'] = restored['accessors'][:len(self.old['accessors'])]
        restored['bufferViews'] = restored['bufferViews'][:len(self.old['bufferViews'])]
        restored['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(restored, self.old)
        self.assertEqual(len(self.doc['accessors']) - len(self.old['accessors']), 4)
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, primitive in enumerate(mesh['primitives']):
                for key, index in primitive['attributes'].items():
                    self.assertEqual(self.doc['meshes'][mi]['primitives'][pi]['attributes'][key], index)
                    np.testing.assert_array_equal(values(self.old, self.original, index), values(self.doc, self.blob, index))

    def test_resource_geometry_and_tangent_basis(self):
        check = audit.Audit(self.path)
        self.assertEqual(check.run()['errors'], [])
        self.assertEqual(check.stats['triangles'], 104564)
        self.assertEqual(check.stats['degenerate_triangles'], 0)
        self.assertTrue(audit.audit_tangent_basis(check)['passed'])

    def test_source_STOP_protected_and_guards(self):
        self.assertEqual(sha(self.claim['source_model']), self.claim['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.claim['STOP_sha256'])
        for key in ('protected_models', 'protected_documents'):
            for path, digest in self.claim[key].items():
                self.assertEqual(sha(path), digest)
        builder = runpy.run_path(str(TOOLS / 'build_column_canopy_color120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'foreign-column-color'):
            with patch.dict(os.environ, {'COLUMN_CANOPY_COLOR120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    builder['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([ColumnColor('test_columns_share_exact_canopy_material')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(ColumnColor)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
