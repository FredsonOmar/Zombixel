"""Independent exported spacing, non-scaling and unchanged vertical layout checks."""
from pathlib import Path
import importlib.util
import json
import re
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-spacing04'
spec = importlib.util.spec_from_file_location('spacing_resource_observer', ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
BASELINE = '--baseline' in sys.argv
MODEL = None if BASELINE else Path(sys.argv[1])


def expected_shift(name):
    front = re.match(r'^window_\d+_(left|right)_(\d+)_', name)
    if front:
        return int(front[2]) / 3 * (-1 if front[1] == 'left' else 1)
    other = re.match(r'^(rear_window|balcony)_\d+_(-?\d+)_', name)
    if other:
        return int(other[2]) / 3
    return {'end_left': -3.5, 'end_right': 3.5, 'parapet_left': -3.5, 'parapet_right': 3.5}.get(name, 0)


class Spacing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((UNIT / 'claim.json').read_text())
        cls.old, cls.original = qa.read(cls.claim['source_model'])
        cls.path = cls.claim['source_model'] if BASELINE else MODEL
        cls.doc, cls.blob = qa.read(cls.path)
        cls.oldnodes = {n['name']: n for n in cls.old['nodes']}
        cls.nodes = {n['name']: n for n in cls.doc['nodes']}

    def test_all_opening_columns_move_outward_rigidly_without_height_change(self):
        translated = 0
        for name, oldnode in self.oldnodes.items():
            shift = expected_shift(name)
            if shift:
                expected = dict(oldnode)
                expected['translation'] = list(oldnode.get('translation', [0, 0, 0]))
                expected['translation'][0] += shift
                self.assertEqual(self.nodes[name], expected, name)
                translated += 1
            elif name.startswith(('entry_', 'window_', 'center_front_wall_span03_')):
                self.assertEqual(self.nodes[name], oldnode, name)
        self.assertGreater(translated, 500)

    def bounds(self, doc, blob, names):
        parts = []
        for node in doc['nodes']:
            if not names(node['name']):
                continue
            for p in doc['meshes'][node['mesh']]['primitives']:
                pos = qa.values(doc, blob, p['attributes']['POSITION'])
                ix = qa.values(doc, blob, p['indices']).reshape(-1).astype(int)
                parts.append(pos[ix].astype(float) + np.asarray(node.get('translation', [0, 0, 0])))
        self.assertTrue(parts)
        points = np.concatenate(parts)
        return points.min(0), points.max(0)

    def test_clearance_next_to_entry_equipment_increases_one_unit(self):
        cabinet = lambda n: n == 'entry_primary_panel96_body'
        window = lambda n: n.startswith('window_0_left_3_')
        old_cab, _ = self.bounds(self.old, self.original, cabinet)
        _, old_window = self.bounds(self.old, self.original, window)
        new_cab, _ = self.bounds(self.doc, self.blob, cabinet)
        _, new_window = self.bounds(self.doc, self.blob, window)
        self.assertAlmostEqual(new_cab[0] - new_window[0] - (old_cab[0] - old_window[0]), 1.0, places=6)
        self.assertGreater(new_cab[0] - new_window[0], 1.0)

    def test_width_28_and_every_structure_height_depth_unchanged(self):
        self.assertEqual(set(self.nodes), set(self.oldnodes))
        for name, node in self.nodes.items():
            oldnode = self.oldnodes[name]
            if node['mesh'] == oldnode['mesh']:
                continue
            oldbounds = self.bounds(self.old, self.original, lambda n: n == name)
            newbounds = self.bounds(self.doc, self.blob, lambda n: n == name)
            np.testing.assert_array_equal(newbounds[0][1:], oldbounds[0][1:])
            np.testing.assert_array_equal(newbounds[1][1:], oldbounds[1][1:])
        lo, hi = self.bounds(self.doc, self.blob, lambda n: n == 'flat_roof')
        np.testing.assert_array_equal([lo[0], hi[0]], [-14., 14.])

    def test_new_vans_resources_and_protected_bytes(self):
        self.assertEqual(self.doc['materials'], self.old['materials'])
        self.assertEqual(self.doc['images'], self.old['images'])
        self.assertEqual(self.doc['meshes'][:len(self.old['meshes'])], self.old['meshes'])
        self.assertEqual(self.blob[:len(self.original)], self.original)
        _, _, _, tris, _ = qa.resource_check(self.path)
        for f in range(5):
            y = .55 + 2.7 * f + 1.4
            for x in (-12, -8, -4, 4, 8, 12):
                hit = qa.z_hit(tris, x + .18, y, 'front')
                if f and abs(x) == 8:
                    self.assertAlmostEqual(hit, 5.32, places=5)
                else:
                    self.assertTrue(hit is not None and 4.05 < hit < 4.3, (f, x, hit))
                back = qa.z_hit(tris, x + .18, y, 'rear')
                self.assertTrue(back is not None and -4.4 < back < -4.2, (f, x, back))
            for x in (-3, 3):
                self.assertAlmostEqual(qa.z_hit(tris, x, y, 'front'), 4.5, places=5)
        for path, digest in self.claim['protected'].items():
            self.assertEqual(qa.sha(path), digest, path)
        self.assertEqual(qa.sha(self.claim['source_model']), self.claim['source_sha256'])


if __name__ == '__main__':
    suite = unittest.TestSuite([Spacing('test_all_opening_columns_move_outward_rigidly_without_height_change')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(Spacing)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
