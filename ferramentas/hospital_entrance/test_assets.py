"""Focused checks on the delivered GLB, not gameplay acceptance."""
import json
import math
from pathlib import Path
import struct
import unittest
from validate_hospital import validate, DEFAULT_GLB


def read_glb():
    raw = DEFAULT_GLB.read_bytes()
    n = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20+n])
    binary = raw[28+n:]
    def values(i):
        a = doc['accessors'][i]
        v = doc['bufferViews'][a['bufferView']]
        width = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'SCALAR': 1}[a['type']]
        fmt = 'f' if a['componentType'] == 5126 else 'I'
        start = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return [struct.unpack_from('<'+fmt*width, binary, start+j*width*4) for j in range(a['count'])]
    return doc, values


class HospitalAssets(unittest.TestCase):
    def test_container_and_images(self):
        report = validate(DEFAULT_GLB)
        self.assertEqual(report['errors'], [])
        self.assertGreater(report['counts']['triangles'], 0)
        self.assertEqual(len(report['images']), 6)

    def test_normal_maps_have_explicit_orthogonal_tangents(self):
        doc, values = read_glb()
        count = 0
        for mesh in doc['meshes']:
            for p in mesh['primitives']:
                if 'normalTexture' not in doc['materials'][p['material']]:
                    continue
                attrs = p['attributes']
                self.assertIn('TANGENT', attrs, mesh['name'])
                for n, t in zip(values(attrs['NORMAL']), values(attrs['TANGENT'])):
                    self.assertAlmostEqual(sum(x*y for x,y in zip(n,t)), 0, places=5)
                    self.assertAlmostEqual(sum(x*x for x in t[:3]), 1, places=5)
                    self.assertIn(t[3], (-1, 1))
                count += 1
        self.assertGreater(count, 0)

    def test_steps_reach_ground_and_landing(self):
        doc, values = read_glb()
        steps = [m for m in doc['meshes'] if m['name'].startswith('stair tread')]
        self.assertEqual(len(steps), 3)
        tops = []
        for mesh in steps:
            points = values(mesh['primitives'][0]['attributes']['POSITION'])
            self.assertAlmostEqual(min(p[1] for p in points), 0, places=5)
            tops.append(max(p[1] for p in points))
        self.assertGreater(max(tops), .35)
        self.assertLess(max(tops), .5)

    def test_mesh_triangles_are_nondegenerate(self):
        doc, values = read_glb()
        for mesh in doc['meshes']:
            p = mesh['primitives'][0]
            pts = values(p['attributes']['POSITION'])
            ix = [v[0] for v in values(p['indices'])]
            for i in range(0,len(ix),3):
                a,b,c = [pts[j] for j in ix[i:i+3]]
                u,v = [b[k]-a[k] for k in range(3)], [c[k]-a[k] for k in range(3)]
                cross = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
                self.assertGreater(sum(x*x for x in cross), 1e-16, mesh['name'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
