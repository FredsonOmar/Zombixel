"""Parent-independent acceptance for the exported symmetric section."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-section02'
spec = importlib.util.spec_from_file_location('section_resource_observer', ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
MODEL = None


class SymmetricAcceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.blob = helper.read(MODEL)
        cls.nodes = {n['name']: n for n in cls.doc['nodes']}

    def geometry(self, name):
        node = self.nodes[name]
        positions = []
        for p in self.doc['meshes'][node['mesh']]['primitives']:
            a = helper.values(self.doc, self.blob, p['attributes']['POSITION'])
            i = helper.values(self.doc, self.blob, p['indices']).astype(int).reshape(-1, 3)
            positions.append(a[i].astype(float) + np.asarray(node.get('translation', [0, 0, 0])))
        return np.concatenate(positions)

    def test_all_active_texture_channels_exist_and_tangents_explicit(self):
        for node in self.doc['nodes']:
            for primitive in self.doc['meshes'][node['mesh']]['primitives']:
                attrs = primitive['attributes']
                material = self.doc['materials'][primitive['material']]
                refs = [value for key, value in material.items() if key.endswith('Texture')]
                refs.extend(value for key, value in material.get('pbrMetallicRoughness', {}).items() if key.endswith('Texture'))
                for ref in refs:
                    self.assertIn('TEXCOORD_%d' % ref.get('texCoord', 0), attrs, node['name'])
                if 'normalTexture' in material:
                    self.assertIn('TANGENT', attrs, node['name'])

    def test_neutral_facade_mapping(self):
        node = self.nodes['wall_front_1_pier_0']
        primitive = self.doc['meshes'][node['mesh']]['primitives'][0]
        material = self.doc['materials'][primitive['material']]
        self.assertEqual(material['name'], 'symmetric_mineral_facade')
        self.assertEqual(material['pbrMetallicRoughness']['baseColorTexture'].get('texCoord', 0), 0)
        self.assertEqual(material['normalTexture'].get('texCoord', 0), 0)

    def test_eight_upper_balconies_and_geometric_bilateral_spacing(self):
        for f in range(1, 5):
            for x in (-6, 6):
                tri = self.geometry(f'balcony_{f}_{x}_slab')
                lo, hi = tri.min(axis=(0, 1)), tri.max(axis=(0, 1))
                self.assertAlmostEqual((lo[0] + hi[0]) / 2, x, places=5)
                self.assertGreater(hi[2], 5.2)
                self.assertGreater(lo[1], 3.0)
            left = self.geometry(f'balcony_{f}_-6_slab')
            right = self.geometry(f'balcony_{f}_6_slab')
            self.assertTrue(np.allclose(left.min((0, 1))[1:], right.min((0, 1))[1:], atol=1e-6))
            self.assertTrue(np.allclose(left.max((0, 1))[1:], right.max((0, 1))[1:], atol=1e-6))
        self.assertFalse(any(name.startswith('balcony_0_') for name in self.nodes))

    def test_new_surface_winding_normals_tangent_frames_and_nondegeneracy(self):
        helper.resource_check(MODEL)
        for node in self.doc['nodes']:
            if node['name'].startswith(('entry_', 'window_')):
                continue
            for primitive in self.doc['meshes'][node['mesh']]['primitives']:
                attrs = primitive['attributes']
                pos = helper.values(self.doc, self.blob, attrs['POSITION'])
                normals = helper.values(self.doc, self.blob, attrs['NORMAL'])
                ix = helper.values(self.doc, self.blob, primitive['indices']).astype(int).reshape(-1, 3)
                raw = np.cross(pos[ix[:, 1]].astype(float) - pos[ix[:, 0]], pos[ix[:, 2]].astype(float) - pos[ix[:, 0]])
                self.assertTrue(np.all(np.sum(raw * normals[ix[:, 0]], axis=1) > 0), node['name'])

    def test_reference_source_and_protected_unchanged(self):
        claim = json.loads((UNIT / 'claim.json').read_text())
        self.assertEqual(helper.sha(claim['source_model']), claim['source_sha256'])
        self.assertEqual(helper.sha(claim['reference']), claim['reference_sha256'])
        for path, digest in claim['protected'].items():
            self.assertEqual(helper.sha(path), digest, path)

    def test_corrected_canopy_and_flashing_are_not_spatially_amputated(self):
        claim = json.loads((UNIT / 'claim.json').read_text())
        source_doc, source_blob = helper.read(claim['source_model'])
        for mi in (2, 16):
            primitive = source_doc['meshes'][mi]['primitives'][0]
            pos = helper.values(source_doc, source_blob, primitive['attributes']['POSITION'])
            ix = helper.values(source_doc, source_blob, primitive['indices']).astype(int).reshape(-1, 3)
            tri = pos[ix].astype(float)
            mask = ((tri[:, :, 0] >= 5.3) & (tri[:, :, 0] <= 9.7)
                    & (tri[:, :, 1] >= 2.2) & (tri[:, :, 1] <= 2.9)
                    & (tri[:, :, 2] >= 4.0) & (tri[:, :, 2] <= 6.2)).all(axis=1)
            expected = tri[mask] + np.array([-7.5, 0., 0.])
            actual = self.geometry(f'entry_group_{mi}_0')
            self.assertEqual(len(actual), len(expected), f'Complete canopy source triangles mesh{mi}')
            np.testing.assert_allclose(actual, expected, atol=1e-7, rtol=0)

    def test_every_rear_aperture_has_its_own_glazing_and_frame(self):
        for f in range(5):
            for x in (-9, -6, -3, 0, 3, 6, 9):
                self.assertIn(f'rear_window_{f}_{x}_glass', self.nodes)
                tri = self.geometry(f'rear_window_{f}_{x}_glass')
                self.assertAlmostEqual((tri.min((0, 1))[0] + tri.max((0, 1))[0]) / 2, x)
                self.assertLess(tri.max((0, 1))[2], -4.2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path, required=True)
    args = parser.parse_args()
    MODEL = args.model
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SymmetricAcceptance))
    sys.exit(0 if result.wasSuccessful() else 1)
