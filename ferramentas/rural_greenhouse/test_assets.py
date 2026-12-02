"""Synthetic controls for the greenhouse validator; no asset changes required."""
import importlib.util
import io
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('greenhouse_validate', Path(__file__).with_name('validate.py'))
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def fixture(path, tangent_w=1, alpha='BLEND', corrupt_image=False):
    from PIL import Image
    data = bytearray()
    views = []
    accessors = []
    def add(payload, kind, count, component=5126, bounds=None):
        while len(data) % 4:
            data.append(0)
        views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(payload)})
        data.extend(payload)
        a = {'bufferView': len(views)-1, 'componentType': component, 'count': count, 'type': kind}
        if bounds:
            a.update(min=bounds[0], max=bounds[1])
        accessors.append(a)
        return len(accessors)-1
    pos = add(struct.pack('<9f', 0,0,0, 1,0,0, 0,1,0), 'VEC3', 3, bounds=([0,0,0],[1,1,0]))
    norm = add(struct.pack('<9f', *( [0,0,1]*3 )), 'VEC3', 3)
    uv = add(struct.pack('<6f', 0,0, 1,0, 0,1), 'VEC2', 3)
    tan = add(struct.pack('<12f', *([1,0,0,tangent_w]*3)), 'VEC4', 3)
    idx = add(struct.pack('<3H', 0,1,2), 'SCALAR', 3, 5123)
    stream = io.BytesIO()
    Image.new('RGBA', (2,2), (1,2,3,128)).save(stream, format='PNG')
    image = stream.getvalue() if not corrupt_image else b'not an image'
    while len(data) % 4:
        data.append(0)
    views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(image)})
    data.extend(image)
    doc = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(data)}], 'bufferViews': views,
           'accessors': accessors, 'images': [{'bufferView': len(views)-1, 'mimeType': 'image/png'}],
           'materials': [{'name': 'vidro', 'alphaMode': alpha, 'pbrMetallicRoughness': {'baseColorFactor': [1,1,1,0.5]}}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': pos, 'NORMAL': norm, 'TEXCOORD_0': uv, 'TANGENT': tan}, 'indices': idx, 'material': 0}]}]}
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    data.extend(b'\0' * (-len(data) % 4))
    blob = struct.pack('<4sII', b'glTF', 2, 12+8+len(text)+8+len(data)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(data), b'BIN\0') + data
    path.write_bytes(blob)


class Controls(unittest.TestCase):
    def test_valid_fixture_and_full_image_decode(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            p = Path(d) / 'fixture.glb'; fixture(p)
            result = validator.inspect(p)
            self.assertEqual(result['errors'], [])
            self.assertTrue(result['image_decode'][0]['decoded'])
            self.assertTrue(result['tangent_basis']['passed'])

    def test_negative_controls(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            p = Path(d) / 'fixture.glb'; fixture(p, tangent_w=-1, alpha='OPAQUE', corrupt_image=True)
            result = validator.inspect(p)
            self.assertEqual(result['status'], 'rejected')
            self.assertFalse(result['tangent_basis']['passed'])
            self.assertFalse(result['image_decode'][0]['decoded'])
            self.assertTrue(any('alphaMode' in e for e in result['errors']))

    def test_unsafe_uri_rejected(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            a = validator.SafeAudit(Path(d) / 'x.glb')
            with self.assertRaises(ValueError):
                a.read_uri('../outside.png')

    def test_missing_asset_does_not_create_report(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as d:
            p = Path(d)
            self.assertEqual(validator.main(['--asset', str(p/'missing.glb'), '--report', str(p/'report.json')]), 2)
            self.assertFalse((p/'report.json').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
