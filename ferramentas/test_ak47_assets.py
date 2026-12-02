"""Focused resource acceptance; not gameplay or human visual approval."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

ROOT=Path(__file__).resolve().parents[1]


def document():
    payload=(ROOT/'assets/weapons/ak47_classic.glb').read_bytes()
    size=struct.unpack_from('<I',payload,12)[0]
    return json.loads(payload[20:20+size])


class AuthorialAKTests(unittest.TestCase):
    def test_parts_are_seven_independent_customization_modules(self):
        data=document()
        expected={'StockModule','ReceiverModule','GripModule','MagazineModule','HandguardModule','BarrelModule','SightModule'}
        children=[data['nodes'][index] for index in data['nodes'][0]['children']]
        self.assertEqual({node['name'] for node in children},expected)
        self.assertTrue(all(node.get('children') for node in children))

    def test_reference_has_dark_grip_and_downward_stock_silhouette(self):
        data=document()
        grip=next((node for node in data['nodes'] if node['name']=='Dark_pistol_grip'),None)
        self.assertIsNotNone(grip,'Photo reference has dark grip, not orange wood')
        primitive=data['meshes'][grip['mesh']]['primitives'][0]
        material=data['materials'][primitive['material']]['pbrMetallicRoughness']
        self.assertNotIn('baseColorTexture',material)
        self.assertLess(max(material['baseColorFactor'][:3]),0.15)
        stock=next(node for node in data['nodes'] if node['name']=='Wood_stock')
        position=data['meshes'][stock['mesh']]['primitives'][0]['attributes']['POSITION']
        self.assertLess(data['accessors'][position]['min'][1],-0.055,
                        'Stock must descend behind body rather than stay rectangular')

    def test_six_pixel_treatments_cover_the_same_revised_model(self):
        path=ROOT/'output/ak47-authorial-v2/pixel-options.json'
        self.assertTrue(path.is_file(),'Six style proposals must actually be rendered')
        manifest=json.loads(path.read_text(encoding='utf-8'))
        expected={'clean','console','outlined','dither','handheld','noir'}
        self.assertEqual({item['id'] for item in manifest['styles']},expected)
        self.assertEqual(len(manifest['styles']),6)
        self.assertEqual(manifest['model_sha256'],hashlib.sha256(
            (ROOT/'assets/weapons/ak47_classic.glb').read_bytes()).hexdigest())
        from PIL import Image
        for item in manifest['styles']:
            self.assertEqual(set(item['views']),{'hero','side','reverse'})
            for rel in item['views'].values():
                with Image.open(ROOT/rel) as image:
                    self.assertEqual(image.mode,'RGBA')
                    self.assertEqual(image.size,(item['resolution'],item['resolution']))
                    self.assertIsNotNone(image.getbbox())
                    self.assertEqual(set(image.getchannel('A').get_flattened_data()),{0,255})
                    if item.get('palette_limit'):
                        colors={pixel[:3] for pixel in image.get_flattened_data() if pixel[3]}
                        self.assertLessEqual(len(colors),item['palette_limit'])


if __name__=='__main__':
    unittest.main()
