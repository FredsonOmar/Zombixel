"""Independent scoped placement, wall-aperture and preservation checks."""
from pathlib import Path
import importlib.util
import json
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-center03'
spec = importlib.util.spec_from_file_location('resource_observer03', ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
BASELINE = '--baseline' in sys.argv
MODEL = Path(sys.argv[1]) if not BASELINE else None


class CenterWindows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((UNIT / 'claim.json').read_text())
        cls.before, cls.original = qa.read(cls.claim['source_model'])
        cls.path = cls.claim['source_model'] if BASELINE else MODEL
        cls.doc, cls.blob = qa.read(cls.path)
        cls.oldnodes = {n['name']: n for n in cls.before['nodes']}
        cls.nodes = {n['name']: n for n in cls.doc['nodes']}

    def test_central_windows_stagger_below_neighbors_not_aligned(self):
        moved = 0
        for name, node in self.oldnodes.items():
            if name.startswith('window_') and '_center_0_' in name:
                expected = dict(node)
                expected['translation'] = list(node['translation'])
                expected['translation'][1] -= 1.0
                self.assertEqual(self.nodes[name], expected, name)
                moved += 1
        self.assertEqual(moved, 48)

    def test_only_center_strip_replaced_other_nodes_and_payload_exact(self):
        replaced = {f'wall_front_{f}_{part}_3' for f in range(5) for part in ('sill', 'header')}
        for name, node in self.oldnodes.items():
            if name.startswith('window_') and '_center_0_' in name:
                continue
            if name in replaced:
                self.assertNotIn(name, self.nodes)
            else:
                self.assertEqual(self.nodes[name], node, name)
        self.assertEqual(self.doc['materials'], self.before['materials'])
        self.assertEqual(self.doc['images'], self.before['images'])
        self.assertEqual(self.doc['meshes'][:len(self.before['meshes'])], self.before['meshes'])
        self.assertEqual(self.blob[:len(self.original)], self.original)
        added = set(self.nodes) - set(self.oldnodes)
        self.assertEqual(added, {f'center_front_wall_span03_{i}' for i in range(5)})

    def test_shifted_openings_visible_old_upper_voids_filled(self):
        _, _, _, tris, _ = qa.resource_check(self.path)
        for f in range(1, 5):
            base = .55 + f * 2.7
            for x in (-.25, .25):
                new_hit = qa.z_hit(tris, x, base + .4, 'front')
                self.assertTrue(new_hit is not None and 4.05 < new_hit < 4.3, (f, x, new_hit))
                filled = qa.z_hit(tris, x, base + 1.8, 'front')
                self.assertAlmostEqual(filled, 4.5, places=5)
        # Observer missing-wall control and a forward occluding face control.
        wall = np.array([[[-.58, 0, 4.5], [.58, 0, 4.5], [0, 14.05, 4.5]]])
        self.assertEqual(qa.z_hit(wall, 0, 5, 'front'), 4.5)
        self.assertIsNone(qa.z_hit(np.empty((0, 3, 3)), 0, 5, 'front'))

    def test_protected_source_reference_and_stop_unchanged(self):
        self.assertEqual(qa.sha(self.claim['source_model']), self.claim['source_sha256'])
        for path, expected in self.claim['protected'].items():
            self.assertEqual(qa.sha(path), expected, path)


if __name__ == '__main__':
    suite = unittest.TestSuite([CenterWindows('test_central_windows_stagger_below_neighbors_not_aligned')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(CenterWindows)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
