"""Finite roof-wall/drain contact samples in actual transformed GLB triangles."""
from pathlib import Path
import json
import unittest
import numpy as np
import audit_export as api

HERE = Path(__file__).resolve().parent
OLD = api.ROOT / 'output/neighborhood-garage-row/pre-roof-contact/assets/garagens_bairro.glb'


def triangles(path):
    audit = api.load('roof_contact_validator', api.ROOT / 'ferramentas/fuel_station/validate.py').Audit(path)
    report = audit.run()
    if report['errors'] or report['warnings']:
        raise AssertionError(report)
    result = {}
    def visit(index, parent):
        node = audit.doc['nodes'][index]
        world = parent @ api.local_matrix(node)
        if 'mesh' in node:
            groups = []
            for primitive in audit.doc['meshes'][node['mesh']]['primitives']:
                points = np.asarray(audit.accessor(primitive['attributes']['POSITION'])[1], dtype=float)
                points = points @ world[:3, :3].T + world[:3, 3]
                indices = np.asarray(audit.accessor(primitive['indices'])[1], dtype=int).reshape(-1, 3)
                groups.extend(points[indices])
            result[node['name']] = np.asarray(groups)
        for child in node.get('children', []):
            visit(child, world)
    for root in audit.doc['scenes'][audit.doc.get('scene', 0)]['nodes']:
        visit(root, np.eye(4))
    return result


def heights(faces, x, z):
    hits = []
    for a, b, c in faces:
        e1, e2 = b - a, c - a
        det = e1[0] * e2[2] - e1[2] * e2[0]
        if abs(det) < 1e-10:
            continue
        dx, dz = x - a[0], z - a[2]
        u = (dx * e2[2] - dz * e2[0]) / det
        v = (e1[0] * dz - e1[2] * dx) / det
        if u >= -1e-7 and v >= -1e-7 and u + v <= 1 + 1e-7:
            hits.append(a[1] + u * e1[1] + v * e2[1])
    return hits


def roof_gaps(path):
    meshes = triangles(path)
    roof = meshes['Cobertura inclinada']
    walls = np.concatenate([value for name, value in meshes.items()
                            if name.startswith(('Parede', 'Verga', 'Fechamento'))])
    samples = [(x, -y) for x in (-5.15, 5.15) for y in (-2.8, -1.4, 0, 1.4, 2.8)]
    samples += [(x, -y) for y in (-3.0, 3.15) for x in (-3.25, 0, 3.25)]
    result = []
    for x, z in samples:
        r, w = heights(roof, x, z), heights(walls, x, z)
        if not r or not w:
            raise AssertionError(('Missing roof/wall coverage', x, z, r, w))
        result.append({'x': x, 'z': z, 'gap_m': min(r) - max(w)})
    return result


class RoofContactTests(unittest.TestCase):
    def test_observer_open_and_closed_controls(self):
        face = np.array([[[-1, 2, -1], [1, 2, -1], [0, 2, 1]]], dtype=float)
        self.assertEqual(heights(face, 0, 0), [2.0])
        self.assertEqual(heights(face, 5, 0), [])

    def test_roof_wall_contacts(self):
        gaps = roof_gaps(api.MODEL)
        self.assertEqual(len(gaps), 16)
        self.assertLessEqual(max(abs(row['gap_m']) for row in gaps), .0001, gaps)

    def test_rejected_snapshot_exposes_real_gap(self):
        self.assertTrue(OLD.is_file())
        self.assertGreater(max(abs(row['gap_m']) for row in roof_gaps(OLD)), .01)

    def test_roof_falls_toward_rear_gutter(self):
        meshes = triangles(api.MODEL)
        roof = meshes['Cobertura inclinada']
        front, rear = max(heights(roof, 0, 3)), max(heights(roof, 0, -3))
        self.assertGreater(front - rear, .10)
        self.assertLess(front - rear, .25)

    def test_downspout_meets_gutter_base(self):
        meshes = triangles(api.MODEL)
        base, pipe = meshes['Calha base'], meshes['Descida']
        self.assertAlmostEqual(base[:, :, 1].min(), pipe[:, :, 1].max(), places=5)
        self.assertGreaterEqual(pipe[:, :, 0].min(), base[:, :, 0].min())
        self.assertLessEqual(pipe[:, :, 0].max(), base[:, :, 0].max())
        self.assertGreaterEqual(pipe[:, :, 2].min(), base[:, :, 2].min())
        self.assertLessEqual(pipe[:, :, 2].max(), base[:, :, 2].max())


if __name__ == '__main__':
    unittest.main(verbosity=2)
