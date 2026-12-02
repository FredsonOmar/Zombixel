"""Focused reception delivery checks; not gameplay or human art approval."""
from pathlib import Path
import hashlib
import importlib.util
import json
import unittest
from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/hospital-reception'
MODEL = ROOT / 'assets/environment_3d/hospital_reception/hospital_reception.glb'
spec = importlib.util.spec_from_file_location('reception_audit', ROOT / 'ferramentas/fuel_station/validate.py')
audit_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class ReceptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        cls.audit = audit_module.Audit(MODEL)
        cls.result = cls.audit.run()

    def test_glb_attributes_and_inventory(self):
        self.assertEqual(self.result['errors'], [])
        self.assertEqual(self.result['warnings'], [])
        self.assertEqual(self.result['statistics']['degenerate_triangles'], 0)
        self.assertEqual(self.result['statistics']['meshes'], self.meta['meshes'])
        self.assertEqual(self.result['statistics']['triangles'], self.meta['triangles'])
        self.assertEqual(sha(MODEL), self.meta['sha256'])
        self.assertGreater(self.meta['triangles'], 100)

    def test_material_sources_and_embedded_images(self):
        self.assertGreater(len(self.meta['sources']), 0)
        for source in self.meta['sources']:
            path = ROOT / source['path']
            self.assertEqual(sha(path), source['sha256'])
            with Image.open(path) as im:
                im.load()
                self.assertGreater(min(im.size), 0)
        stats = self.result['statistics']
        self.assertGreater(stats['images'], 0)
        self.assertEqual(stats['images'], stats['decoded_images'])
        self.assertTrue(all('uri' not in im for im in self.audit.doc['images']))

    def test_counter_and_keyboard_have_real_support(self):
        def bounds(name):
            node = next(n for n in self.audit.doc['nodes'] if n.get('name') == name)
            self.assertNotIn('rotation', node)
            self.assertNotIn('scale', node)
            primitive = self.audit.doc['meshes'][node['mesh']]['primitives'][0]
            positions = self.audit.accessor(primitive['attributes']['POSITION'])[1]
            t = node.get('translation', [0, 0, 0])
            return ([min(p[i] for p in positions) + t[i] for i in range(3)],
                    [max(p[i] for p in positions) + t[i] for i in range(3)])
        keyboard = bounds('Teclado')
        main, wing = bounds('Tampo principal'), bounds('Tampo retorno')
        for axis in (0, 2):
            self.assertGreaterEqual(keyboard[0][axis], main[0][axis] - .001, 'Keyboard floats off desk')
            self.assertLessEqual(keyboard[1][axis], main[1][axis] + .001, 'Keyboard floats off desk')
        self.assertLessEqual(abs(keyboard[0][1] - main[1][1]), .006)
        panel = bounds('Balcao retorno')
        for x in (panel[0][0], panel[1][0]):
            for z in (panel[0][2], panel[1][2]):
                self.assertTrue(any(b[0][0]-.001 <= x <= b[1][0]+.001 and b[0][2]-.001 <= z <= b[1][2]+.001 for b in (main, wing)), 'Counter panel extends beyond all worktops')
        overlap = [min(main[1][i], wing[1][i]) - max(main[0][i], wing[0][i]) for i in (0, 2)]
        self.assertFalse(all(d > .001 for d in overlap), 'Coplanar counter worktops overlap')

    def test_rendered_model_and_decoded_pixels(self):
        report = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(report['model_sha256'], sha(MODEL))
        self.assertEqual({r['view'] for r in report['images']}, {'hero', 'front', 'reverse', 'detail', 'staff'})
        for row in report['images']:
            path = ROOT / row['file']
            self.assertEqual(sha(path), row['sha256'])
            with Image.open(path) as im:
                im.load()
                self.assertEqual(im.size, (1200, 900))
                self.assertGreater(max(ImageStat.Stat(im.convert('RGB')).stddev), 5)

    def test_actual_launcher_and_owned_lifetime(self):
        report = json.loads((OUT / 'browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual([r['mode'] for r in report['results']], ['close', 'crash', 'unchanged-reopen'])
        self.assertTrue(report['orbit'] and report['zoom'])
        self.assertEqual(report['render_errors'], [])
        for r in report['results']:
            self.assertEqual(r['sha256'], sha(MODEL))
            self.assertTrue(r['listener_closed'] and r['supervisor_closed'] and r['browser_closed'])
            self.assertEqual(r['launcher_exit'], 0)

    def test_protected_previous_asset_and_gameplay(self):
        baseline = json.loads((OUT / 'protected-baseline.json').read_text(encoding='utf-8'))
        for path, expected in baseline.items():
            self.assertEqual(sha(ROOT / path), expected, path)

    def test_review_validates_without_model_write(self):
        spec = importlib.util.spec_from_file_location('reception_review', Path(__file__).with_name('review.py'))
        review = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(review)
        before = sha(MODEL)
        page, runtime, path, meta = review.prepare()
        self.assertEqual(path, MODEL)
        self.assertEqual(sha(MODEL), before)
        self.assertIn(b'/asset.glb', page)
        self.assertNotIn(b'base64,', page)
        self.assertNotIn(b'setInterval', runtime)
        self.assertLess(len(page), 12000)


if __name__ == '__main__':
    unittest.main(verbosity=2)
