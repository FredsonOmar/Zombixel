"""Guardhouse resource checks; no gameplay or aesthetic approval assertions."""
from pathlib import Path
import hashlib
import importlib.util
import json
import unittest
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/guardhouse'
MODEL=ROOT/'assets/environment_3d/guardhouse/guarita.glb'
spec=importlib.util.spec_from_file_location('_guardhouse_glb_audit',ROOT/'ferramentas/hospital_corridors/validate.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class GuardhouseChecks(unittest.TestCase):
    def test_integrity(self):
        result=audit.Audit(MODEL).run()
        self.assertEqual(result['errors'],[])
        self.assertEqual(result['metrics']['degenerate_triangles'],0)
        self.assertEqual(len(result['metrics']['images']),6)
        self.assertTrue(all(i['decoded'] for i in result['metrics']['images']))
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

    def test_all_surface_attributes(self):
        doc,_,_=audit.load_glb(MODEL)
        for mesh in doc['meshes']:
            for primitive in mesh['primitives']:
                self.assertTrue({'POSITION','NORMAL','TANGENT','TEXCOORD_0'}<=primitive['attributes'].keys(),mesh['name'])

    def test_inventory_sources_and_previous_asset(self):
        meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        report=audit.Audit(MODEL).run()
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(),meta['sha256'])
        for metric in ('meshes','triangles'):
            self.assertEqual(meta[metric],report['metrics'][metric])
        for source in meta['sources']:
            self.assertEqual(source['sha256'],hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest())
        baseline=json.loads((OUT/'protected-baseline.json').read_text())
        self.assertEqual(baseline['protected_bus_shelter_sha256'],hashlib.sha256((ROOT/'assets/environment_3d/bus_shelter/ponto_onibus.glb').read_bytes()).hexdigest())
        self.assertFalse(meta['visual_approval'])
        self.assertEqual(meta['id'],'guardhouse')

    def test_distinct_design(self):
        doc,_,_=audit.load_glb(MODEL)
        names=[n.get('name','') for n in doc['nodes']]
        for fragment in ('Janela frontal vidro','Janela direita vidro','Janela esquerda vidro','Porta fechada','Degrau inferior','Laje com beiral','Tubo descida','Quadro serviço'):
            self.assertTrue(any(fragment in name for name in names),fragment)
        self.assertEqual(len([n for n in names if n.startswith('Janela') and 'vidro' in n]),9)
        for forbidden in ('Cancela','Portao','Portão','Cerca'):
            self.assertFalse(any(forbidden in n for n in names))

    def test_exported_paint_tint(self):
        doc,_,_=audit.load_glb(MODEL)
        meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        self.assertEqual(len(meta['material_tint_factors']),3)
        for material in doc['materials']:
            if material['name'] in meta['material_tint_factors']:
                self.assertEqual(material['pbrMetallicRoughness']['baseColorFactor'],meta['material_tint_factors'][material['name']])

    def test_render_files(self):
        from PIL import Image
        record=json.loads((OUT/'render-manifest.json').read_text())
        self.assertEqual(record['model_sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest())
        self.assertEqual(len(record['images']),3)
        for entry in record['images']:
            image_path=ROOT/entry['file']
            self.assertEqual(hashlib.sha256(image_path.read_bytes()).hexdigest(),entry['sha256'])
            with Image.open(image_path) as image:
                image.load()
                self.assertEqual(image.size,(1200,820))


if __name__=='__main__':
    unittest.main(verbosity=2)
