"""Focused resource tests; these do not claim Godot/gameplay acceptance."""
import hashlib
import io
import json
import math
from pathlib import Path
import unittest

from PIL import Image, ImageChops
from validate import Audit

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / 'assets/environment_3d/soviet_housing'
OUTPUT = ROOT / 'output/soviet-housing-low'


class HousingAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audits = []
        for variant in ('conservado', 'envelhecido'):
            audit = Audit(MODELS / ('bloco_baixo_' + variant + '.glb'))
            cls.audits.append((audit, audit.run()))

    def test_both_glbs_have_valid_geometry(self):
        for audit, result in self.audits:
            self.assertEqual(result['errors'], [], str(audit.path))
            self.assertGreater(result['statistics']['triangles'], 0)
            self.assertEqual(result['statistics']['degenerate_triangles'], 0)

    def test_variants_share_geometry(self):
        a, b = [entry[0] for entry in self.audits]
        def architecture(audit):
            return {m['name'].replace('aged_mineral_render','mineral_render').replace('preserved_mineral_render','mineral_render'):m for m in audit.doc['meshes'] if m['name']!='exposed_undercoat'}
        aa,bb=architecture(a),architecture(b)
        self.assertEqual(set(aa),set(bb))
        for name in aa:
            ma,mb=aa[name],bb[name]
            self.assertEqual(len(ma['primitives']), len(mb['primitives']))
            for pa, pb in zip(ma['primitives'], mb['primitives']):
                for attribute in ('POSITION', 'NORMAL'):
                    self.assertEqual(a.accessor(pa['attributes'][attribute])[1], b.accessor(pb['attributes'][attribute])[1])
                self.assertEqual(a.accessor(pa['indices'])[1], b.accessor(pb['indices'])[1])

    def test_glazing_occupies_five_storeys(self):
        for audit, _ in self.audits:
            meshes = [m for m in audit.doc['meshes'] if m['name'].startswith('window_glazing')]
            self.assertGreater(len(meshes), 0)
            points = [p for mesh in meshes for p in audit.accessor(mesh['primitives'][0]['attributes']['POSITION'])[1]]
            # These are the authoring recipe's five floor centers, not surveyed dimensions.
            floors = {round((p[1] - 1.97) / 2.7) for p in points}
            self.assertEqual(floors, {0, 1, 2, 3, 4})

    def test_front_geometry_projects_past_z_5_3(self):
        for audit, _ in self.audits:
            # This producer stores world-space coordinates directly in POSITION.
            # Reject transformed nodes rather than measuring the wrong coordinate space.
            for node in audit.doc.get('nodes', []):
                self.assertNotIn('matrix', node)
                self.assertEqual(node.get('translation', [0, 0, 0]), [0, 0, 0])
                self.assertEqual(node.get('rotation', [0, 0, 0, 1]), [0, 0, 0, 1])
                self.assertEqual(node.get('scale', [1, 1, 1]), [1, 1, 1])
            projected = []
            for mesh in audit.doc['meshes']:
                for primitive in mesh['primitives']:
                    points = audit.accessor(primitive['attributes']['POSITION'])[1]
                    indices = ([i[0] for i in audit.accessor(primitive['indices'])[1]]
                               if 'indices' in primitive else range(len(points)))
                    projected.extend(points[i] for i in indices if points[i][2] > 5.3)
            self.assertTrue(projected, f'{audit.path}: no referenced geometry beyond glTF z=5.3')
            self.assertTrue(all(math.isfinite(c) for p in projected for c in p))

    def test_mineral_surfaces_use_pbr_maps_and_valid_tangents(self):
        for audit,_ in self.audits:
            found=0
            for mesh in audit.doc['meshes']:
                for primitive in mesh['primitives']:
                    material=audit.doc['materials'][primitive['material']]
                    if material['name'] not in ('preserved_mineral_render','aged_mineral_render','exposed_concrete'):
                        continue
                    found+=1
                    self.assertIn('normalTexture',material)
                    self.assertIn('metallicRoughnessTexture',material['pbrMetallicRoughness'])
                    normal=audit.accessor(primitive['attributes']['NORMAL'])[1]
                    tangent=audit.accessor(primitive['attributes']['TANGENT'])[1]
                    self.assertEqual(len(normal),len(tangent))
                    for n,t in zip(normal,tangent):
                        self.assertAlmostEqual(sum(n[i]*t[i] for i in range(3)),0,places=5)
                        self.assertAlmostEqual(sum(t[i]*t[i] for i in range(3)),1,places=5)
                        self.assertIn(t[3],(-1,1))
            self.assertEqual(found,2)

    def test_material_images_decode_and_are_distinct(self):
        decoded = []
        for audit, _ in self.audits:
            materials = audit.doc.get('materials', [])
            textures = audit.doc.get('textures', [])
            used = set()
            def collect(value):
                if isinstance(value, dict):
                    for key, child in value.items():
                        if key.endswith('Texture') and isinstance(child, dict) and 'index' in child:
                            used.add(child['index'])
                        collect(child)
                elif isinstance(value, list):
                    for child in value:
                        collect(child)
            for material in materials:
                collect(material)
            self.assertTrue(used, f'{audit.path}: no material textures')
            variant_images = []
            for texture_id in sorted(used):
                image_def = audit.doc['images'][textures[texture_id]['source']]
                image_data = (audit.read_uri(image_def['uri']) if 'uri' in image_def
                              else bytes(audit.view(image_def['bufferView'])[0]))
                with Image.open(io.BytesIO(image_data)) as image:
                    image.load()
                    self.assertGreater(image.width * image.height, 0)
                    variant_images.append(image.convert('RGB'))
            decoded.append(variant_images)
        self.assertTrue(any(a.size != b.size or ImageChops.difference(a, b).getbbox()
                            for a, b in zip(*decoded)) or len(decoded[0]) != len(decoded[1]),
                        'variant material textures are identical')

    def test_selected_reference_was_preserved(self):
        path = ROOT / 'docs/main/references/soviet-buildings/reference_1.jpg'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), '1d27e65e53fd926f7da90c0dd44d3c9d9deeb49a11583c598730c209a0a42169')

    def test_matte_paint_and_concrete_keep_roughness_floor(self):
        for audit,_ in self.audits:
            surfaces=[m for m in audit.doc['materials'] if m['name'] in ('painted_frames','exposed_concrete','aged_mineral_render','preserved_mineral_render') or m['name'].startswith('panel_') and m['name']!='panel_joint']
            self.assertEqual(len(surfaces),8)
            for material in surfaces:
                pbr=material['pbrMetallicRoughness']
                tex=audit.doc['textures'][pbr['metallicRoughnessTexture']['index']]
                source=audit.doc['images'][tex['source']]
                image=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));image.load()
                low=image.convert('RGB').getchannel('G').getextrema()[0]/255*pbr['roughnessFactor']
                self.assertGreaterEqual(low,.74,material['name'])

    def test_balcony_panel_palette_is_restrained_and_warm(self):
        from PIL import ImageStat
        for audit,_ in self.audits:
            panels=[m for m in audit.doc['materials'] if m['name'].startswith('panel_') and m['name']!='panel_joint']
            self.assertEqual(len(panels),5)
            for material in panels:
                tex=audit.doc['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]
                source=audit.doc['images'][tex['source']]
                image=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));image.load()
                means=ImageStat.Stat(image.convert('RGB')).mean
                self.assertLess(max(means)-min(means),30)
                self.assertGreaterEqual(means[0],means[2])

    def test_flat_rooftop_has_three_raised_service_housings(self):
        for audit,_ in self.audits:
            meshes=[m for m in audit.doc['meshes'] if m['name']=='roof_service_render']
            self.assertEqual(len(meshes),1)
            points=audit.accessor(meshes[0]['primitives'][0]['attributes']['POSITION'])[1]
            self.assertGreaterEqual(min(p[1] for p in points),14.20)
            high=[p for p in points if p[1]>15.30]
            self.assertTrue(high)
            centers=(-16.5,7.5,22.5)
            occupied={min(range(3),key=lambda i:abs(p[0]-centers[i])) for p in high}
            self.assertEqual(occupied,{0,1,2})
            self.assertTrue(all(min(abs(p[0]-c) for c in centers)<1.8 for p in high))
            self.assertEqual(audit.doc['nodes'][0]['extras']['roof_reference_scope']['type'],'flat_roof')

    def test_roof_dishes_have_curved_geometry_above_deck(self):
        for audit,_ in self.audits:
            meshes=[m for m in audit.doc['meshes'] if m['name']=='roof_dish_shell']
            self.assertEqual(len(meshes),1)
            primitive=meshes[0]['primitives'][0]
            points=audit.accessor(primitive['attributes']['POSITION'])[1]
            normals=audit.accessor(primitive['attributes']['NORMAL'])[1]
            self.assertGreater(min(p[1] for p in points),14.6)
            centers=(-22,-5,12)
            self.assertEqual({min(range(3),key=lambda i:abs(p[0]-centers[i])) for p in points},{0,1,2})
            self.assertGreater(len({tuple(round(c,2) for c in n) for n in normals}),30)

    def test_user_roof_references_are_preserved(self):
        expected=['8252faf2738d718eeee4f41f30167778c730f1bb31be91cf4f133b028fc8794c','6916445dd21d6a192f5878e4ab94d297ae8e416091dffa2c8e5d4f0f6be0a859','c835155db690d37731e81006677d3b96bf43e4094c294aefe85c5c20b4cd295f']
        for i,digest in enumerate(expected,1):
            path=ROOT/'docs/main/references/soviet-buildings'/('user-roof-'+str(i)+'.png')
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
            image=Image.open(path);image.load()
            self.assertGreater(image.width*image.height,0)

    def test_twelve_actual_render_files_decode(self):
        for variant in ('conservado', 'envelhecido'):
            for angle in ('frente', 'traseira', 'detalhe','material','cobertura','cobertura_detalhe'):
                image = Image.open(OUTPUT / (variant + '_' + angle + '.png')); image.load()
                self.assertEqual(image.size, (1600, 820))
                self.assertGreater(len(image.convert('RGB').getcolors(1_500_000)), 100)


if __name__ == '__main__':
    unittest.main(verbosity=2)
