"""Independent blue-finish absence, plaster mapping, shape and resource checks."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entrance-plaster120'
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


class EntrancePlaster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.original = read(cls.claim['source_model'])
        cls.path = Path(cls.claim['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_entrada_rebocada.glb'
        cls.doc, cls.blob = read(cls.path)

    def test_no_blue_finish_on_primary_wall(self):
        count = 0
        for mi, mesh in enumerate(self.doc['meshes']):
            for pi, primitive in enumerate(mesh['primitives']):
                if primitive['material'] not in (17, 53):
                    continue
                xyz = records(self.doc, self.blob, mi, pi)['POSITION']
                mask = ((xyz[:, :, 0] >= 5.9) & (xyz[:, :, 0] <= 9.01) & (xyz[:, :, 1] >= -.01) & (xyz[:, :, 1] <= 3.4) & (xyz[:, :, 2] >= 4.05) & (xyz[:, :, 2] <= 4.56)).all(axis=1)
                count += int(mask.sum())
        self.assertEqual(count, 0, 'Blue paint still visible on selected primary entrance surfaces')

    def test_plaster_identity_UV_and_all_selected_geometry(self):
        changed = 0
        for group in self.claim['groups']:
            mi, pi = group['mesh'], group['primitive']
            dest = 2 if mi == 29 else pi
            prim = self.doc['meshes'][mi]['primitives'][dest]
            self.assertEqual(prim['material'], 0)
            old = records(self.old, self.original, mi, pi)
            new = records(self.doc, self.blob, mi, dest)
            ids = group['triangles']
            for key in ('POSITION', 'NORMAL', 'TANGENT'):
                np.testing.assert_array_equal(old[key][ids], new[key])
            expected_uv0 = old['TEXCOORD_0'][ids] * np.float32(group['uv0_scale'])
            np.testing.assert_array_equal(new['TEXCOORD_0'], expected_uv0)
            xyz = old['POSITION'][ids].astype(float)
            expected_uv1 = np.empty_like(new['TEXCOORD_1'])
            expected_uv1[:, :, 0] = (xyz[:, :, 0] + 27.0) / 72.0
            expected_uv1[:, :, 1] = 1.0 - xyz[:, :, 1] / 16.1
            np.testing.assert_allclose(new['TEXCOORD_1'], expected_uv1, atol=6e-8, rtol=0)
            changed += len(ids)
        self.assertEqual(changed, 190)
        self.assertEqual(self.doc['materials'], self.old['materials'])
        self.assertEqual(self.doc['textures'], self.old['textures'])
        self.assertEqual(self.doc['images'], self.old['images'])

    def test_every_other_corner_and_JSON_binary_exact(self):
        selected = {(g['mesh'], g['primitive']): g['triangles'] for g in self.claim['groups']}
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, primitive in enumerate(mesh['primitives']):
                if (mi, pi) in selected and mi != 29:
                    continue
                old = records(self.old, self.original, mi, pi)
                new = records(self.doc, self.blob, mi, pi)
                mask = np.ones(len(old['POSITION']), bool)
                mask[selected.get((mi, pi), [])] = False
                for key in old:
                    np.testing.assert_array_equal(old[key][mask], new[key])
                self.assertEqual(self.doc['meshes'][mi]['primitives'][pi]['material'], primitive['material'])
        restored = copy.deepcopy(self.doc)
        restored['meshes'][29]['primitives'].pop()
        for mi, pi in selected:
            restored['meshes'][mi]['primitives'][pi] = copy.deepcopy(self.old['meshes'][mi]['primitives'][pi])
        restored['nodes'][0]['extras'].pop('entrance_plaster120')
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

    def test_source_STOP_protected_and_guards(self):
        self.assertEqual(sha(self.claim['source_model']), self.claim['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.claim['STOP_sha256'])
        for key in ('protected_models', 'protected_documents'):
            for path, digest in self.claim[key].items():
                self.assertEqual(sha(path), digest)
        builder = runpy.run_path(str(TOOLS / 'build_entrance_plaster120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'foreign-entrance-plaster'):
            with patch.dict(os.environ, {'ENTRANCE_PLASTER120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    builder['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([EntrancePlaster('test_no_blue_finish_on_primary_wall')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(EntrancePlaster)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
