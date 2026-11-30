"""Focused delivery/resource tests, not gameplay or human art acceptance."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/fuel-station'
MODEL = ROOT / 'assets/environment_3d/fuel_station/fuel_station.glb'
sys.path.insert(0, str(Path(__file__).parent))
from validate import Audit


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class FuelStationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        cls.audit = Audit(MODEL)
        cls.result = cls.audit.run()

    def test_container_attributes_and_inventory(self):
        self.assertEqual(self.result['errors'], [])
        self.assertEqual(self.result['warnings'], [])
        self.assertEqual(self.result['statistics']['degenerate_triangles'], 0)
        self.assertEqual(self.result['statistics']['meshes'], self.meta['meshes'])
        self.assertEqual(self.result['statistics']['triangles'], self.meta['triangles'])
        self.assertEqual(sha(MODEL), self.meta['sha256'])

    def test_prior_bad_bevel_is_rejected(self):
        bad = Audit(OUT / 'rejected-v1/fuel_station.glb').run()
        self.assertEqual(bad['status'], 'rejected')
        self.assertTrue(any('tangent' in e.lower() for e in bad['errors']))

    def test_four_pumps_and_hoses(self):
        nodes = self.audit.doc['nodes']
        for prefix, count in [('Cabeca bomba', 4), ('Mangueira curva', 4), ('Bico apoiado', 4), ('Alca exterior bico', 4), ('Saida curva bico', 4), ('Coluna', 4)]:
            self.assertEqual(sum(n.get('name', '').startswith(prefix) for n in nodes), count, prefix)

    def test_provenance_and_images(self):
        self.assertGreaterEqual(len(self.meta['sources']), 10)
        for source in self.meta['sources']:
            path = ROOT / source['path']
            self.assertEqual(sha(path), source['sha256'], source['path'])
            with Image.open(path) as im:
                im.load()
                self.assertGreaterEqual(min(im.size), 512)
        self.assertEqual(self.result['statistics']['images'], self.result['statistics']['decoded_images'])
        self.assertTrue(all('uri' not in im for im in self.audit.doc['images']))

    def test_rendered_export_hash_and_pixels(self):
        manifest = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['model_sha256'], sha(MODEL))
        self.assertEqual({r['view'] for r in manifest['images']}, {'hero', 'front', 'reverse', 'detail'})
        for row in manifest['images']:
            p = ROOT / row['file']
            self.assertEqual(sha(p), row['sha256'])
            with Image.open(p) as im:
                im.load()
                self.assertEqual(im.size, (1000, 650))
                self.assertGreater(max(ImageStat.Stat(im.convert('RGB')).stddev), 5)

    def test_real_launcher_lifecycle(self):
        browser = json.loads((OUT / 'browser-validation.json').read_text(encoding='utf-8'))
        self.assertEqual([r['mode'] for r in browser['results']], ['close', 'crash', 'unchanged-reopen'])
        self.assertTrue(browser['orbit'] and browser['zoom'])
        self.assertEqual(browser['render_errors'], [])
        for row in browser['results']:
            self.assertEqual(row['sha256'], sha(MODEL))
            self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
            self.assertEqual(row['launcher_exit'], 0)

    def test_prepare_is_model_read_only(self):
        spec = importlib.util.spec_from_file_location('fuel_station_review', Path(__file__).with_name('review.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        before = sha(MODEL)
        page, runtime, model, meta = module.prepare()
        self.assertEqual(model, MODEL)
        self.assertEqual(sha(MODEL), before)
        self.assertIn(b'/asset.glb', page)
        self.assertNotIn(b'base64,', page)
        self.assertNotIn(b'setInterval', runtime)
        self.assertLess(len(page), 12000)


if __name__ == '__main__':
    unittest.main(verbosity=2)
