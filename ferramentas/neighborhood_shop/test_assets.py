"""Focused tests of the exported shop, not gameplay acceptance."""
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas/soviet_housing'))
from validate import Audit

MODEL = ROOT / 'assets/environment_3d/neighborhood_shop/neighborhood_shop.glb'
OUTPUT = ROOT / 'output/neighborhood-shop'


class ShopAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = Audit(MODEL)
        cls.result = cls.audit.run()
        cls.meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))

    def test_export_integrity(self):
        self.assertEqual(self.result['errors'], [])
        self.assertEqual(self.result['statistics']['degenerate_triangles'], 0)
        self.assertEqual(self.result['statistics']['meshes'], self.meta['meshes'])
        self.assertEqual(self.result['statistics']['triangles'], self.meta['triangles'])
        self.assertGreater(self.meta['triangles'], 0)

    def test_provenance_hash(self):
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(), self.meta['sha256'])

    def test_all_embedded_images_decode(self):
        self.assertGreater(len(self.audit.doc['images']), 0)
        for image in self.audit.doc['images']:
            with Image.open(io.BytesIO(self.audit.view(image['bufferView'])[0])) as decoded:
                decoded.load()
                self.assertGreater(min(decoded.size), 0)

    def test_pbr_maps_and_tangent_basis(self):
        mapped = 0
        for mesh in self.audit.doc['meshes']:
            for primitive in mesh['primitives']:
                material = self.audit.doc['materials'][primitive['material']]
                if 'normalTexture' not in material:
                    continue
                mapped += 1
                self.assertIn('metallicRoughnessTexture', material['pbrMetallicRoughness'])
                attributes = primitive['attributes']
                self.assertIn('TEXCOORD_0', attributes)
                self.assertIn('TANGENT', attributes)
                normals = self.audit.accessor(attributes['NORMAL'])[1]
                tangents = self.audit.accessor(attributes['TANGENT'])[1]
                self.assertEqual(len(normals), len(tangents))
                for normal, tangent in zip(normals, tangents):
                    self.assertAlmostEqual(sum(normal[i] * tangent[i] for i in range(3)), 0, places=5)
                    self.assertAlmostEqual(sum(tangent[i] ** 2 for i in range(3)), 1, places=5)
                    self.assertIn(tangent[3], (-1, 1))
        self.assertEqual(mapped, 3)

    def test_render_hashes_match_delivered_model(self):
        for view in ('front_3quarter', 'rear_roof', 'facade_detail'):
            image = OUTPUT / (view + '.png')
            with Image.open(image) as decoded:
                decoded.load()
                self.assertGreater(min(decoded.size), 0)
            report = json.loads((OUTPUT / (view + '.json')).read_text(encoding='utf-8'))
            self.assertEqual(report['model_sha256'], self.meta['sha256'])
            self.assertEqual(report['png_sha256'], hashlib.sha256(image.read_bytes()).hexdigest())
            self.assertEqual(report['view'], view)
        self.assertEqual(len(self.audit.doc['materials']), self.meta['materials'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
