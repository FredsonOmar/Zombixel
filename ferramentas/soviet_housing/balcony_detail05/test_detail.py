"""Independent balcony detail and exact approved-composition preservation."""
from pathlib import Path
import importlib.util
import json
import sys
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-detail05'
spec = importlib.util.spec_from_file_location('balcony_resource_qa', ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
BASELINE = '--baseline' in sys.argv
MODEL = None if BASELINE else Path(sys.argv[1])


class BalconyDetail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claim = json.loads((UNIT/'claim.json').read_text())
        cls.old, cls.source_blob = qa.read(cls.claim['source_model'])
        cls.path = cls.claim['source_model'] if BASELINE else MODEL
        cls.doc, cls.blob = qa.read(cls.path)
        cls.nodes = {n['name']: n for n in cls.doc['nodes']}

    def triangles(self, node):
        parts = []
        for primitive in self.doc['meshes'][node['mesh']]['primitives']:
            positions = qa.values(self.doc, self.blob, primitive['attributes']['POSITION'])
            indices = qa.values(self.doc, self.blob, primitive['indices']).astype(int).reshape(-1, 3)
            parts.append(positions[indices].astype(float) + np.asarray(node.get('translation', [0, 0, 0])))
        return np.concatenate(parts)

    def test_eight_balconies_have_sash_and_real_siding_relief(self):
        for floor in range(1, 5):
            for side in ('left', 'right'):
                prefix = f'balcony05_{floor}_{side}'
                self.assertIn(prefix+'_top_header', self.nodes)
                self.assertIn(prefix+'_lower_sill', self.nodes)
                for rib in range(8):
                    self.assertIn(prefix+f'_front_rib_{rib}', self.nodes)
                    for sign in (-1, 1):
                        self.assertIn(prefix+f'_side_rib_{rib}_{sign}', self.nodes)
                sash = [n for n in self.nodes if n.startswith(prefix+'_sash_')]
                self.assertEqual(len(sash), 16)

    def test_approved_source_nodes_meshes_textures_glass_exact(self):
        for before, after in zip(self.old['nodes'], self.doc['nodes'][:len(self.old['nodes'])]):
            name = before['name']
            if name.startswith('balcony_') and ('_panel_front' in name or '_panel_side_' in name):
                restored = dict(after)
                restored['mesh'] = before['mesh']
                self.assertEqual(restored, before)
                source_mesh = self.old['meshes'][before['mesh']]
                current_mesh = self.doc['meshes'][after['mesh']]
                self.assertEqual(len(source_mesh['primitives']), len(current_mesh['primitives']))
                for source_primitive, current_primitive in zip(source_mesh['primitives'], current_mesh['primitives']):
                    normalized = dict(current_primitive)
                    material = self.doc['materials'][current_primitive['material']]
                    self.assertEqual(material['name'], 'balcony05_lower_cladding')
                    self.assertLess(max(material['pbrMetallicRoughness']['baseColorFactor'][:3]), .4)
                    normalized['material'] = source_primitive['material']
                    self.assertEqual(normalized, source_primitive)
            else:
                self.assertEqual(after, before)
        self.assertEqual(self.doc['meshes'][:len(self.old['meshes'])], self.old['meshes'])
        self.assertEqual(self.doc['materials'][:len(self.old['materials'])], self.old['materials'])
        self.assertEqual(self.doc['images'], self.old['images'])
        self.assertEqual(self.doc['textures'], self.old['textures'])
        self.assertEqual(self.blob[:len(self.source_blob)], self.source_blob)
        additions = self.doc['nodes'][len(self.old['nodes']):]
        self.assertTrue(additions)
        self.assertTrue(all(n['name'].startswith('balcony05_') for n in additions))

    def test_new_details_inside_balcony_envelope_and_geometry_valid(self):
        qa.resource_check(self.path)
        for node in self.doc['nodes'][len(self.old['nodes']):]:
            name = node['name']
            floor = int(name.split('_')[1])
            side = name.split('_')[2]
            center = -8 if side == 'left' else 8
            base = .55 + floor * 2.7
            tri = self.triangles(node)
            low, high = tri.min((0,1)), tri.max((0,1))
            self.assertTrue(low[0] >= center-1.15-1e-5 and high[0] <= center+1.15+1e-5, name)
            self.assertGreaterEqual(low[1], base+.18-1e-5, name)
            self.assertLessEqual(high[1], base+2.55+1e-5, name)
            self.assertGreaterEqual(low[2], 4.49-1e-5, name)
            self.assertLessEqual(high[2], 5.37+1e-5, name)
            for p in self.doc['meshes'][node['mesh']]['primitives']:
                a = p['attributes']
                ix = qa.values(self.doc,self.blob,p['indices']).astype(int).reshape(-1,3)
                pos = qa.values(self.doc,self.blob,a['POSITION'])[ix].astype(float)
                n = qa.values(self.doc,self.blob,a['NORMAL'])[ix]
                cross = np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
                self.assertTrue(np.all((cross*n[:,0]).sum(1)>0),name)

    def test_protected_original_model_and_scoped_approval_unchanged(self):
        self.assertEqual(qa.sha(self.claim['source_model']),self.claim['source_sha256'])
        self.assertEqual(qa.sha(self.claim['reference']),self.claim['reference_sha256'])
        for path,expected in self.claim['protected'].items():
            self.assertEqual(qa.sha(path),expected,path)


if __name__ == '__main__':
    suite = unittest.TestSuite([BalconyDetail('test_eight_balconies_have_sash_and_real_siding_relief')]) if BASELINE else unittest.defaultTestLoader.loadTestsFromTestCase(BalconyDetail)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
