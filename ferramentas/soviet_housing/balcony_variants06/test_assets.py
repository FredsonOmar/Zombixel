"""Independent offline GLB checks; does not run a builder or write evidence.

Run --baseline to demonstrate that the claimed source is not the stripped shell.
Default checks existing raw-a and raw-b. Finite rays are not full opening proofs.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-variants06'
SPEC = importlib.util.spec_from_file_location('independent_section_qa', ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(qa)
NAMES = ('shell', 'open_rail', 'glazed_smooth', 'glazed_siding', 'glazed_aged')
CLAIM = json.loads((UNIT / 'claim.json').read_text(encoding='utf-8'))
SOURCE = Path(CLAIM['source_model'])
BASELINE = False


def active(doc):
    seen = set()
    todo = list(doc['scenes'][doc.get('scene', 0)]['nodes'])
    while todo:
        index = todo.pop()
        if index in seen:
            raise AssertionError('duplicate or cyclic active node')
        seen.add(index)
        todo.extend(doc['nodes'][index].get('children', []))
    return seen


def balcony(node):
    return node.get('name', '').startswith('balcony_')


def source_and_shell(path):
    old, blob = qa.read(SOURCE)
    new, new_blob = qa.read(path)
    old_active, new_active = active(old), active(new)
    removed = {i for i in old_active if balcony(old['nodes'][i]) and not old['nodes'][i]['name'].endswith(('_slab', '_cap'))}
    assert len(removed) == 96, len(removed)
    assert new_active == old_active - removed, ('active source nodes changed', len(new_active), len(old_active - removed))
    for i in old_active - removed:
        assert new['nodes'][i] == old['nodes'][i], old['nodes'][i].get('name')
    for key in ('meshes', 'accessors', 'bufferViews', 'materials', 'images', 'textures', 'samplers'):
        assert new.get(key, []) == old.get(key, []), key
    assert blob == new_blob, 'source binary payload changed'


def hits(tris, x, y):
    # Against exported triangles only, along Z; not the solid AABB.
    a = tris[:, 0].astype(float)
    u = tris[:, 1].astype(float) - a
    v = tris[:, 2].astype(float) - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    valid = abs(det) > 1e-12
    a, u, v, det = a[valid], u[valid], v[valid], det[valid]
    dx, dy = x - a[:, 0], y - a[:, 1]
    s = (dx * v[:, 1] - dy * v[:, 0]) / det
    t = (u[:, 0] * dy - u[:, 1] * dx) / det
    ok = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9)
    z = (a[:, 2] + s * u[:, 2] + t * v[:, 2])[ok]
    return z[(z >= 4.49) & (z <= 5.38)]


class BalconyAssets(unittest.TestCase):
    def test_claimed_source_unchanged(self):
        self.assertEqual(qa.sha(SOURCE), CLAIM['source_sha256'])
        for path, digest in CLAIM['protected'].items():
            self.assertEqual(qa.sha(path), digest, path)

    def test_shell_exact_active_nodes_and_resources(self):
        source_and_shell(SOURCE if BASELINE else UNIT / 'raw-a/shell.glb')

    def test_repeatable_identical_file_bytes(self):
        for name in NAMES:
            with self.subTest(name=name):
                a, b = (UNIT / directory / (name + '.glb') for directory in ('raw-a', 'raw-b'))
                self.assertEqual(hashlib.sha256(a.read_bytes()).digest(), hashlib.sha256(b.read_bytes()).digest())

    def test_variant_geometry_bounds_attributes_and_rays(self):
        meshes = {}
        documents = {}
        for name in NAMES[1:]:
            with self.subTest(name=name):
                path = UNIT / 'raw-a' / (name + '.glb')
                doc, blob, groups, tri, _ = qa.resource_check(path)
                self.assertTrue(active(doc))
                self.assertTrue(groups)
                lo, hi = tri.min(axis=(0, 1)), tri.max(axis=(0, 1))
                self.assertTrue(np.all(lo >= [-1.16, .15, 4.48]), (name, lo))
                self.assertTrue(np.all(hi <= [1.16, 2.56, 5.38]), (name, hi))
                for _, attrs in groups:
                    self.assertTrue({'POSITION', 'NORMAL', 'TANGENT', 'TEXCOORD_0'} <= attrs.keys())
                    normal = attrs['NORMAL'].astype(float)
                    p = attrs['POSITION'].astype(float)
                    uv = attrs['TEXCOORD_0'].astype(float)
                    e1, e2 = p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]
                    d1, d2 = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]
                    det = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]
                    self.assertTrue(np.all(abs(det) > 1e-12))
                    t = (e1*d2[:, 1, None]-e2*d1[:, 1, None])/det[:, None]
                    b = (e2*d1[:, 0, None]-e1*d2[:, 0, None])/det[:, None]
                    t /= np.linalg.norm(t, axis=1)[:, None]
                    actual = attrs['TANGENT'].astype(float)
                    self.assertTrue(np.all(np.sum(actual[:, :, :3]*t[:, None, :], axis=2) > .9999))
                    handed = np.sum(np.cross(normal, actual[:, :, :3])*b[:, None, :], axis=2)*actual[:, :, 3]
                    self.assertTrue(np.all(handed > 0))
                    face = np.cross(attrs['POSITION'][:, 1] - attrs['POSITION'][:, 0], attrs['POSITION'][:, 2] - attrs['POSITION'][:, 0])
                    self.assertTrue(np.all((face[:, None, :] * normal).sum(axis=2) > 0), name)
                    for value in attrs.values():
                        self.assertTrue(np.isfinite(value).all())
                meshes[name] = tri
                documents[name] = doc
        self.assertNotEqual(meshes['glazed_smooth'].tobytes(), meshes['glazed_siding'].tobytes(), 'siding must change real geometry')
        self.assertNotEqual(documents['glazed_smooth'].get('materials'), documents['glazed_aged'].get('materials'), 'aged finish must differ')
        # Samples lie within a single clear front pane rather than on frame edges.
        for x in (-.82, -.27, .28, .83):
            self.assertEqual(len(hits(meshes['open_rail'], x, 1.8)), 0, x)
            for name in NAMES[2:]:
                self.assertGreater(len(hits(meshes[name], x, 1.8)), 0, (name, x))
        self.assertTrue(len(hits(np.array([[[0., 0., 5.], [1., 0., 5.], [0., 1., 5.]]]), .2, .2)))
        self.assertFalse(len(hits(np.empty((0, 3, 3)), .2, .2)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    BASELINE = args.baseline
    suite = unittest.TestSuite([BalconyAssets('test_shell_exact_active_nodes_and_resources')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(BalconyAssets)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
