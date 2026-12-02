"""Independent grounded-door placement, visibility, preservation and resource checks."""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, os, runpy, sys, unittest
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
T = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/door-ground120'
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


def records(doc, blob, p):
    ix = v(doc, blob, p['indices']).astype(int).reshape(-1, 3)
    return {k: v(doc, blob, a)[ix] for k, a in p['attributes'].items()}


def ray_intersections(tris, point, axis):
    uv = [a for a in range(3) if a != axis]
    candidates = np.where(((tris[:, :, uv].min(1) <= point) & (tris[:, :, uv].max(1) >= point)).all(1))[0]
    hits = []
    for ti in candidates:
        t = tris[ti].astype(float)
        matrix = np.stack((t[1, uv] - t[0, uv], t[2, uv] - t[0, uv]), axis=1)
        if abs(np.linalg.det(matrix)) < 1e-13:
            continue
        a, b = np.linalg.solve(matrix, np.array(point) - t[0, uv])
        if min(a, b, 1 - a - b) >= -1e-6:
            hits.append(float(t[0, axis] + a * (t[1, axis] - t[0, axis]) + b * (t[2, axis] - t[0, axis])))
    return hits


class DoorGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads((OUT / 'claim.json').read_text())
        cls.old, cls.ob = rd(cls.c['source_model'])
        cls.path = Path(cls.c['source_model']) if BASELINE else OUT / 'candidate/bloco_baixo_video_envelhecido_porta_no_chao.glb'
        cls.doc, cls.blob = rd(cls.path)
        cls.delta = -float(np.float32(.718))

    def test_frame_feet_on_ground_not_old_platform_height(self):
        xyz = records(self.doc, self.blob, self.doc['meshes'][57]['primitives'][0])['POSITION']
        self.assertEqual(float(xyz[:, :, 1].min()), 0.0, 'Door frame still above ground')
        for mi in (35, 56):
            a = records(self.doc, self.blob, self.doc['meshes'][mi]['primitives'][0])['POSITION']
            self.assertGreater(float(a[:, :, 1].min()), 0.0)
            self.assertLess(float(a[:, :, 1].min()), .011)

    def test_complete_door_hardware_reveals_backing_move_rigidly_only_Y(self):
        groups = [(mi, pi, None) for mi in (35, 56, 57, 58, 59, 60) for pi in range(len(self.old['meshes'][mi]['primitives']))]
        groups += [(3, 1, list(range(28))), (11, 0, list(range(1596, 1652))), (1, 0, list(range(7520, 7604)))]
        count = 0
        for mi, pi, ids in groups:
            a = records(self.old, self.ob, self.old['meshes'][mi]['primitives'][pi])
            after = records(self.doc, self.blob, self.doc['meshes'][mi]['primitives'][pi])
            ids = np.arange(len(a['POSITION'])) if ids is None else np.array(ids)
            target_ids = ids - 28 if (mi, pi) == (1, 0) else ids
            for key in a:
                expected = a[key][ids].copy()
                if key == 'POSITION':
                    expected[:, :, 1] = (expected[:, :, 1].astype(float) + self.delta).astype('<f4')
                np.testing.assert_array_equal(after[key][target_ids], expected)
            count += len(ids)
        self.assertEqual(count, 400)

    def test_platform_removed_no_concrete_in_primary_entrance(self):
        a = records(self.doc, self.blob, self.doc['meshes'][16]['primitives'][0])['POSITION']
        within = ((a[:, :, 0] > 6.39) & (a[:, :, 0] < 8.61) & (a[:, :, 1] >= 0) & (a[:, :, 1] < .731) & (a[:, :, 2] > 4.15) & (a[:, :, 2] < 4.82)).all(1)
        self.assertEqual(int(within.sum()), 0)

    def test_headwall_fills_old_upper_opening_without_moving_canopy(self):
        a = records(self.old, self.ob, self.old['meshes'][47]['primitives'][0])
        z = records(self.doc, self.blob, self.doc['meshes'][47]['primitives'][0])
        expected = a['POSITION'][:2].copy()
        y = expected[:, :, 1]
        expected[:, :, 1] = np.where(y < 2.8, (y.astype(float) + self.delta).astype('<f4'), y)
        np.testing.assert_array_equal(z['POSITION'][:2], expected)
        uv = np.stack(((expected[:, :, 0].astype(float) - 5.9) / 3.2, (3.3 - expected[:, :, 1].astype(float)) / 2.8), axis=2).astype('<f4')
        np.testing.assert_array_equal(z['TEXCOORD_1'][:2], uv)
        np.testing.assert_array_equal(z['POSITION'][2:], a['POSITION'][2:])

    def test_other_triangles_materials_corners_exact(self):
        selected = {}
        dropped = {}
        for group in self.c['move_groups'] + self.c['headwall_groups']:
            selected.setdefault((group['mesh'], group['primitive']), set()).update(group['triangles'])
        for group in self.c['drop_groups']:
            dropped[(group['mesh'], group['primitive'])] = set(group['triangles'])
        for mi, mesh in enumerate(self.old['meshes']):
            for pi, p in enumerate(mesh['primitives']):
                if (mi, pi) == (0, 0):
                    continue
                a = records(self.old, self.ob, p)
                z = records(self.doc, self.blob, self.doc['meshes'][mi]['primitives'][pi])
                ids = [i for i in range(len(a['POSITION'])) if i not in dropped.get((mi, pi), set())]
                unselected = np.array([i not in selected.get((mi, pi), set()) for i in ids])
                for key in a:
                    np.testing.assert_array_equal(a[key][ids][unselected], z[key][unselected])
        obj = copy.deepcopy(self.doc)
        for mi, pi in set(selected) | set(dropped) | {(0, 0)}:
            obj['meshes'][mi]['primitives'][pi] = copy.deepcopy(self.old['meshes'][mi]['primitives'][pi])
        obj['nodes'][0]['extras'].pop('door_ground120')
        obj['accessors'] = obj['accessors'][:len(self.old['accessors'])]
        obj['bufferViews'] = obj['bufferViews'][:len(self.old['bufferViews'])]
        obj['buffers'] = copy.deepcopy(self.old['buffers'])
        self.assertEqual(obj, self.old)
        self.assertEqual(self.blob[:len(self.ob)], self.ob)

    def test_foundation_notch_has_no_door_blocker_and_keeps_adjacent_foundation(self):
        a = records(self.doc, self.blob, self.doc['meshes'][0]['primitives'][0])['POSITION']
        for x in (-20, 6.5, 6.72, 6.8, 7.5, 8.2, 8.28, 8.5, 20):
            for y in (.01, .27, .54):
                hits = ray_intersections(a, (x, y), 2)
                self.assertTrue(hits)
                self.assertAlmostEqual(max(hits), 4.14 if 6.725 < x < 8.275 else 4.5, delta=1e-5)
        for x in (6.8, 7.5, 8.2):
            for z in (4.2, 4.35, 4.48):
                self.assertFalse(ray_intersections(a, (x, z), 1), 'Foundation cap passes through lowered aperture')

    def test_front_rays_hit_door_to_floor_and_green_wall_above(self):
        surfaces = []
        for mesh in self.doc['meshes']:
            for p in mesh['primitives']:
                surfaces.append((p['material'], records(self.doc, self.blob, p)['POSITION']))
        for x in (7.1, 7.3, 7.7, 7.9):
            for y in (.03, .2, .5, 1.3, 1.9, 2.3, 2.6):
                hits = [(z, mat) for mat, a in surfaces for z in ray_intersections(a, (x, y), 2)]
                z, mat = max(hits)
                expected = 'primary_headwall_bluegreen61' if y > 2.2 else 'primary_entrance_brown_leaf'
                self.assertEqual(self.doc['materials'][mat]['name'], expected, (x, y, z))

    def test_resources_normals_tangents_and_no_degenerate_faces(self):
        audit = h.Audit(self.path)
        self.assertEqual(audit.run()['errors'], [])
        self.assertEqual(audit.stats['degenerate_triangles'], 0)
        self.assertTrue(h.audit_tangent_basis(audit)['passed'])
        self.assertEqual(len(self.doc['meshes']), 134)

    def test_output_guards_sources_STOP_and_saved_assets(self):
        self.assertEqual(sha(self.c['source_model']), self.c['source_sha256'])
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'), self.c['STOP_sha256'])
        for group in ('protected_models', 'protected_documents'):
            for p, digest in self.c[group].items():
                self.assertEqual(sha(p), digest)
        mod = runpy.run_path(str(T / 'build_door_ground120.py'))
        for dest in (OUT, OUT / 'candidate', OUT.parent / 'unowned-ground-door'):
            with patch.dict(os.environ, {'DOOR_GROUND120_OUT': str(dest)}):
                with self.assertRaisesRegex(RuntimeError, 'Fresh owned'):
                    mod['main']()


if __name__ == '__main__':
    suite = unittest.TestSuite([DoorGround('test_frame_feet_on_ground_not_old_platform_height')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(DoorGround)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
