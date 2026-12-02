"""Read-only GLB tests. No Godot, generated reports, or asset modifications.

python -B -m unittest discover -s ferramentas/neighborhood_garage_row -p test_assets.py -v
Garage-specific tests skip explicitly until the export exists. Named component
and support/contact tests remain pending until the builder's conventions exist.
"""
import importlib.util
import math
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('garage_export_audit', HERE/'audit_export.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AuditLogicTests(unittest.TestCase):
    def test_uv_handedness_negative_control(self):
        tangent = module.load('test_tangent', module.ROOT/'ferramentas/structure_completion_batch/tangent_check.py')
        points = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
        uv = [(0, 0), (1, 0), (0, 1)]
        normals = [(0, 0, 1)]*3
        good = tangent.triangle_basis(points, uv, normals, [(1, 0, 0, 1)]*3)
        bad = tangent.triangle_basis(points, uv, normals, [(1, 0, 0, -1)]*3)
        flat = tangent.triangle_basis(points, [(0, 0)]*3, normals, [(1, 0, 0, 1)]*3)
        self.assertEqual(good['bad_corners'], 0)
        self.assertEqual(bad['bad_corners'], 3)
        self.assertTrue(flat['uv_degenerate'])

    def test_node_transform(self):
        node = {'translation': [10, 20, 30], 'scale': [2, 3, 4]}
        p = module.local_matrix(node) @ [1, 1, 1, 1]
        self.assertEqual(p.tolist(), [12, 23, 34, 1])

    def test_missing_glb_fails_closed(self):
        result = module.audit(HERE/'__missing_model__.glb')
        self.assertFalse(result['passed'])
        self.assertTrue(result['glb']['errors'])

    def test_alpha_modes_and_invalid_factor(self):
        class Fake:
            doc = {'materials': [{'alphaMode': 'BLEND', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, .3]}},
                                 {'alphaMode': 'OPAQUE'},
                                 {'alphaMode': 'MASK', 'alphaCutoff': .4},
                                 {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 2]}}]}
        result = module.material_alpha(Fake())
        self.assertEqual([m['mode'] for m in result['materials']], ['BLEND', 'OPAQUE', 'MASK'])
        self.assertEqual(result['materials'][0]['factor_alpha'], .3)
        self.assertEqual(result['materials'][2]['cutoff'], .4)
        self.assertEqual(len(result['errors']), 1)


@unittest.skipUnless(module.MODEL.is_file(), 'garage GLB not yet available')
class GarageExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = module.audit(module.MODEL)

    def test_real_container_and_rasters(self):
        glb = self.report['glb']
        self.assertEqual(glb['errors'], [])
        self.assertEqual(glb['warnings'], [])
        self.assertGreater(glb['statistics']['triangles'], 0)
        self.assertEqual(glb['statistics']['degenerate_triangles'], 0)
        self.assertEqual(glb['statistics']['images'], glb['statistics']['decoded_images'])

    def test_real_uv_tangent_basis(self):
        t = self.report['tangent']
        self.assertIsNotNone(t)
        self.assertTrue(t['passed'], t)
        self.assertGreater(t['checked_corners'], 0)

    def test_world_bounds_and_scene_instances(self):
        geometry = self.report['scene_geometry']
        self.assertIsNotNone(geometry, self.report['additional_errors'])
        self.assertGreater(geometry['mesh_instances'], 0)
        self.assertTrue(all(math.isfinite(x) and x > 0 for x in geometry['dimensions']))
        self.assertTrue(all(row['vertices'] > 0 for row in geometry['nodes']))

    def test_three_doors_and_supports(self):
        nodes = self.report['scene_geometry']['nodes']
        get = lambda name: [n for n in nodes if n['name'] == name][0]
        doors = [get(f'Portao_{i}') for i in (1, 2, 3)]
        base = get('Base'); verga = get('Verga')
        for i, door in enumerate(doors, 1):
            soleira = get(f'Soleira_{i}')
            self.assertAlmostEqual(soleira['min'][1], base['max'][1], places=5)
            self.assertLessEqual(abs(door['min'][1]-soleira['max'][1]), .021)
            self.assertLessEqual(abs(door['max'][1]-verga['min'][1]), .011)
            for name in (f'Tira_{i}', f'Tira_{i}.001', f'Puxador_{i}'):
                support = get(name)
                self.assertLessEqual(abs(support['min'][2]-door['max'][2]), .001, name)
            self.assertEqual(len([n for n in nodes if n['name'].startswith(f'Junta_{i}')]), 5)
        self.assertTrue(doors[0]['max'][0] < doors[1]['min'][0] and doors[1]['max'][0] < doors[2]['min'][0])
        pillars = [n for n in nodes if n['name'].startswith('Pilastra')]
        self.assertEqual(len(pillars),4)
        for p in pillars:
            self.assertAlmostEqual(p['min'][1],base['max'][1],places=5)
            self.assertAlmostEqual(p['max'][1],verga['min'][1],places=5)

    def test_material_alpha_inventory(self):
        alpha = self.report['alpha']
        self.assertIsNotNone(alpha, self.report['additional_errors'])
        self.assertEqual(alpha['errors'], [])
        self.assertTrue(alpha['materials'])
        self.assertEqual(self.report['additional_errors'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
