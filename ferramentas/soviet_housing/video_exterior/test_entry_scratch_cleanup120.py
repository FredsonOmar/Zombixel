"""Independent seam criteria, resource audit and exact non-target preservation."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
T = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-scratch-cleanup120/corrected'
BASELINE = '--baseline' in sys.argv
saved = sys.argv[:]
sys.argv = [sys.argv[0]]
try:
    h = runpy.run_path(str(T / 'test_panel96.py'))['h']
finally:
    sys.argv = saved
rd = runpy.run_path(str(T / 'build_bulb81.py'))['read']
val = runpy.run_path(str(T / 'build_patch127.py'))['values']
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
IDS = [7446, 7447, 7472, 7473, 7522, 7523, 7524, 7525]


def records(d, b, p):
    ix = val(d, b, p['indices']).astype(int).reshape(-1, 3)
    return {k: val(d, b, a)[ix] for k, a in p['attributes'].items()}


class EntryScratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.ob = rd(cls.c['source_model'])
        cls.path = Path(cls.c['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_entrada_sem_riscos.glb'
        cls.doc, cls.blob = rd(cls.path)

    def test_vertical_junctions_are_flat_painted_and_continuous(self):
        if BASELINE:
            a = records(self.doc, self.blob, self.doc['meshes'][1]['primitives'][0])['POSITION'][IDS]
        else:
            p = self.doc['meshes'][1]['primitives'][-1]
            self.assertEqual(self.doc['materials'][p['material']]['name'], 'primary_headwall_bluegreen61')
            data = records(self.doc, self.blob, p)
            a = data['POSITION']
            np.testing.assert_array_equal(data['NORMAL'], np.broadcast_to(np.float32([0, 0, 1]), a.shape))
            np.testing.assert_array_equal(data['TANGENT'], np.broadcast_to(np.float32([1, 0, 0, 1]), a.shape[:-1] + (4,)))
            uv = np.stack(((a[:, :, 0].astype(float) - 5.9) / 3.2, (3.3 - a[:, :, 1].astype(float)) / 2.8), 2).astype(np.float32)
            np.testing.assert_array_equal(data['TEXCOORD_1'], uv)
        np.testing.assert_array_equal(a[:, :, 2], np.full((8, 3), 4.5, dtype=np.float32), err_msg='Residual V groove above entrance frame')

    def test_exact_unselected_triangles_and_selected_XY_UV0(self):
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, p in enumerate(mesh['primitives']):
                old = records(self.old, self.ob, p)
                new = records(self.doc, self.blob, self.doc['meshes'][mi]['primitives'][pi])
                keep = np.ones(len(old['POSITION']), bool)
                if (mi, pi) == (1, 0):
                    keep[IDS] = False
                    fix = records(self.doc, self.blob, self.doc['meshes'][mi]['primitives'][-1])
                    np.testing.assert_array_equal(old['POSITION'][IDS, :, :2], fix['POSITION'][:, :, :2])
                    for key in old:
                        if key not in ('POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_1'):
                            np.testing.assert_array_equal(old[key][IDS], fix[key])
                for key in old:
                    np.testing.assert_array_equal(old[key][keep], new[key])

    def test_complete_JSON_and_old_binary_prefix_preserved(self):
        obj = copy.deepcopy(self.doc)
        obj['meshes'][1] = copy.deepcopy(self.old['meshes'][1])
        obj['nodes'][0]['extras'].pop('entry_scratch_cleanup120')
        obj['accessors'] = obj['accessors'][:len(self.old['accessors'])]
        obj['bufferViews'] = obj['bufferViews'][:len(self.old['bufferViews'])]
        obj['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(obj, self.old)
        self.assertEqual(self.blob[:len(self.ob)], self.ob)

    def test_resource_geometry_and_tangent_integrity(self):
        a = h.Audit(self.path)
        self.assertEqual(a.run()['errors'], [])
        self.assertEqual(a.stats['degenerate_triangles'], 0)
        self.assertEqual(a.stats['triangles'], 104722)
        self.assertTrue(h.audit_tangent_basis(a)['passed'])
        self.assertEqual(len(self.doc['meshes']), 134)

    def test_guard_rejects_existing_root_and_foreign_outputs(self):
        mod = runpy.run_path(str(T / 'build_entry_scratch_cleanup120.py'))
        for dest in (OUT / 'candidate', OUT, OUT.parent / 'foreign'):
            with patch.dict(os.environ, {'ENTRY_SCRATCH120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    mod['main']()
        self.assertFalse((OUT.parent / 'foreign').exists())

    def test_source_saved_variants_STOP_and_protected_models_exact(self):
        self.assertEqual(sha(self.c['source_model']), self.c['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.c['STOP_sha256'])
        for group in ('protected_models', 'protected_documents'):
            for p, dig in self.c[group].items():
                self.assertEqual(sha(p), dig)


if __name__ == '__main__':
    suite = unittest.TestSuite([EntryScratch('test_vertical_junctions_are_flat_painted_and_continuous')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(EntryScratch)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
