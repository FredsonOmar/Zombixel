"""Artifact/resource tests; these do not assert gameplay or aesthetic approval."""
from pathlib import Path
import hashlib
import importlib.util
import json
import unittest
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('_glb_audit', ROOT/'ferramentas/hospital_corridors/validate.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
MODEL = ROOT/'assets/environment_3d/bus_shelter/ponto_onibus.glb'


class BusShelterChecks(unittest.TestCase):
    def test_glb_integrity(self):
        result = audit.Audit(MODEL).run()
        self.assertEqual(result['errors'], [])
        self.assertEqual(result['metrics']['degenerate_triangles'], 0)
        self.assertTrue(result['metrics']['meshes'] > 0)
        self.assertTrue(all(i['decoded'] for i in result['metrics']['images']))
        self.assertEqual(len(result['metrics']['images']), 6)
        (ROOT/'output/bus-shelter/validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

    def test_inventory_and_sources(self):
        meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        result = audit.Audit(MODEL).run()
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(), meta['sha256'])
        self.assertEqual(result['metrics']['meshes'], meta['meshes'])
        self.assertEqual(result['metrics']['triangles'], meta['triangles'])
        for source in meta['sources']:
            self.assertEqual(hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest(), source['sha256'])
        self.assertFalse(meta['visual_approval'])

    def test_geometry_and_materials(self):
        doc, binary, _ = audit.load_glb(MODEL)
        names = [n.get('name','') for n in doc['nodes']]
        for fragment in ('Cobertura curva', 'Coluna', 'Ripa assento', 'Vidro retorno lateral', 'Descida pluvial'):
            self.assertTrue(any(fragment in n for n in names), fragment)
        inspector = audit.Audit(MODEL)
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                self.assertTrue({'POSITION','NORMAL','TEXCOORD_0','TANGENT'} <= primitive['attributes'].keys())
        glass = next(m for m in doc['materials'] if m['name']=='Vidro fumê transparente')
        self.assertEqual(glass['alphaMode'], 'BLEND')
        self.assertGreater(glass['extensions']['KHR_materials_transmission']['transmissionFactor'], .5)
        roof_node = next(n for n in doc['nodes'] if n.get('name')=='Cobertura curva')
        mesh = doc['meshes'][roof_node['mesh']]
        self.assertTrue(sum(inspector.accessors[p['attributes']['POSITION']]['count'] for p in mesh['primitives']) > 90)

    def test_fresh_renders_match_asset(self):
        from PIL import Image
        record = json.loads((ROOT/'output/bus-shelter/render-manifest.json').read_text())
        self.assertEqual(record['model_sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest())
        self.assertEqual(len(record['images']),3)
        for entry in record['images']:
            path = ROOT/entry['file']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),entry['sha256'])
            with Image.open(path) as image:
                image.load()
                self.assertEqual(image.size,(1200,820))


if __name__ == '__main__':
    unittest.main(verbosity=2)
