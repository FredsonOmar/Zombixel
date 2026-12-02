"""Wall continuity, protrusion removal, exact preservation and resource checks."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-wall-overlays120'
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


def triangles(doc, blob, mi, pi):
    p = doc['meshes'][mi]['primitives'][pi]
    return values(doc, blob, p['attributes']['POSITION'])[values(doc, blob, p['indices']).astype(int).reshape(-1, 3)]


def front_hit(tris, x, y):
    # Independent XY barycentrics, descending ray from exterior positiveZ.
    a = tris[:, 0].astype(float)
    u = tris[:, 1].astype(float) - a
    v = tris[:, 2].astype(float) - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    mask = abs(det) > 1e-12
    a, u, v, det = a[mask], u[mask], v[mask], det[mask]
    dx, dy = x - a[:, 0], y - a[:, 1]
    s = (dx * v[:, 1] - dy * v[:, 0]) / det
    t = (u[:, 0] * dy - u[:, 1] * dx) / det
    hit = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
    z = a[:, 2] + s * u[:, 2] + t * v[:, 2]
    hits = z[hit & (z < 5)]
    return None if not len(hits) else float(hits.max())


class WallOverlays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.original = read(cls.c['source_model'])
        cls.path = Path(cls.c['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_parede_sem_ressaltos.glb'
        cls.doc, cls.blob = read(cls.path)
        cls.all = np.concatenate([triangles(cls.doc, cls.blob, mi, pi) for mi, m in enumerate(cls.doc['meshes']) for pi in range(len(m['primitives']))])

    def test_removed_protrusion_and_underlying_wall_continuous(self):
        self.assertEqual(len(self.doc['meshes'][47]['primitives']), 2)
        for x in (6.15, 6.4, 6.6, 8.4, 8.6, 8.85):
            for y in (.60, 1.0, 1.5, 1.84, 1.85, 1.86, 1.90, 2.15):
                z = front_hit(self.all, x, y)
                self.assertIsNotNone(z, (x, y))
                self.assertAlmostEqual(z, 4.5, delta=2e-6, msg=str((x, y, z)))
        # Observer negative control: an artificial forward wall face must be detected.
        control = np.array([[[8.3, 1.8, 4.55], [8.95, 1.8, 4.55], [8.6, 1.9, 4.55]]], dtype='<f4')
        self.assertGreater(front_hit(np.concatenate([self.all, control]), 8.6, 1.85), 4.54)

    def test_retained_JSON_and_entire_binary_exact(self):
        restored = copy.deepcopy(self.doc)
        restored['meshes'][47] = copy.deepcopy(self.old['meshes'][47])
        restored['nodes'][0]['extras'].pop('entry_wall_overlays120')
        self.assertEqual(restored, self.old)
        self.assertEqual(self.blob, self.original)
        self.assertEqual(self.doc['meshes'][47]['primitives'], self.old['meshes'][47]['primitives'][:2])
        self.assertEqual(sum(self.old['accessors'][p['indices']]['count'] // 3 for p in self.old['meshes'][47]['primitives'][2:]), 120)

    def test_resources_geometry_tangent_basis(self):
        a = audit.Audit(self.path)
        self.assertEqual(a.run()['errors'], [])
        self.assertEqual(a.stats['triangles'], 104416)
        self.assertEqual(a.stats['degenerate_triangles'], 0)
        self.assertTrue(audit.audit_tangent_basis(a)['passed'])

    def test_source_STOP_protected_and_output_guards(self):
        self.assertEqual(sha(self.c['source_model']), self.c['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.c['STOP_sha256'])
        for key in ('protected_models', 'protected_documents'):
            for path, digest in self.c[key].items():
                self.assertEqual(sha(path), digest)
        mod = runpy.run_path(str(TOOLS / 'build_entry_wall_overlays120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'foreign-wall-overlay'):
            with patch.dict(os.environ, {'ENTRY_WALL_OVERLAYS120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    mod['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([WallOverlays('test_removed_protrusion_and_underlying_wall_continuous')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(WallOverlays)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
