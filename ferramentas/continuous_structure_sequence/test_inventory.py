"""Container-only positive/negative controls; no worker files read or changed."""
import importlib.util
import json
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location('parent_inventory', Path(__file__).with_name('verify_inventory.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture(attributes=None, count=3):
    doc = {'meshes': [{'primitives': [{'attributes': attributes if attributes is not None else {'POSITION': 0, 'NORMAL': 0, 'TANGENT': 0, 'TEXCOORD_0': 0}, 'indices': 0}]}], 'accessors': [{'count': count}]}
    text = json.dumps(doc).encode('utf-8')
    text += b' ' * (-len(text) % 4)
    return struct.pack('<4sIIII', b'glTF', 2, 20 + len(text), len(text), int.from_bytes(b'JSON', 'little')) + text


class InventoryTests(unittest.TestCase):
    def test_container_counts(self):
        self.assertEqual(module.inspect_glb(fixture())['triangles'], 1)

    def test_truncated_container_rejected(self):
        with self.assertRaises(ValueError):
            module.inspect_glb(fixture()[:-1])

    def test_missing_tangent_rejected(self):
        with self.assertRaises(ValueError):
            module.inspect_glb(fixture({'POSITION': 0, 'NORMAL': 0, 'TEXCOORD_0': 0}))

    def test_zero_triangles_rejected(self):
        with self.assertRaises(ValueError):
            module.inspect_glb(fixture(count=0))

    def test_invalid_triangle_count_rejected(self):
        with self.assertRaises(ValueError):
            module.inspect_glb(fixture(count=4))


if __name__ == '__main__':
    unittest.main()
