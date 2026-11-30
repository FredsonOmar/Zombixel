"""Focused resource checks for the four pitched-roof model exports."""
import hashlib
import io
import json
from pathlib import Path
import unittest
from PIL import Image
from validate import Audit

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/soviet-housing-variations'
EXPECTED={style+'_'+condition for style in ('duas_aguas','quatro_aguas') for condition in ('conservado','envelhecido')}


class RoofVariations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads((OUT/'variations-manifest.json').read_text(encoding='utf-8'))
        cls.audits={}
        for entry in cls.doc['items']:
            audit=Audit(Path(entry['model']));result=audit.run()
            cls.audits[entry['id']]=(entry,audit,result)

    def test_exact_batch_and_model_hashes(self):
        self.assertEqual(set(self.audits),EXPECTED)
        self.assertEqual(len(self.doc['items']),len(EXPECTED))
        for entry,audit,_ in self.audits.values():
            self.assertEqual(hashlib.sha256(audit.path.read_bytes()).hexdigest(),entry['sha256'])

    def test_structure_and_images(self):
        for entry,audit,result in self.audits.values():
            self.assertEqual(result['errors'],[],entry['id'])
            self.assertEqual(audit.stats['degenerate_triangles'],0)
            self.assertGreater(audit.stats['triangles'],0)
            for source in audit.doc['images']:
                image=Image.open(io.BytesIO(bytes(audit.view(source['bufferView'])[0])));image.load()
                self.assertGreater(image.width*image.height,0)

    def test_two_vs_four_actual_upward_roof_planes(self):
        for entry,audit,_ in self.audits.values():
            mesh=next(m for m in audit.doc['meshes'] if m['name']=='pitched_roof_sheet')
            normals=audit.accessor(mesh['primitives'][0]['attributes']['NORMAL'])[1]
            up={tuple(round(c,3) for c in n) for n in normals if n[1]>.2}
            self.assertEqual(len(up),2 if entry['roof_style']=='duas_aguas' else 4)
            has_gable=any(m['name']=='roof_gable_infill' for m in audit.doc['meshes'])
            self.assertEqual(has_gable,entry['roof_style']=='duas_aguas')

    def test_existing_flat_exports_unchanged(self):
        for name,digest in self.doc['protected_flat_models'].items():
            self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(),digest)

    def test_existing_facade_geometry_unchanged(self):
        bases={}
        for condition in ('conservado','envelhecido'):
            a=Audit(ROOT/'assets/environment_3d/soviet_housing'/('bloco_baixo_'+condition+'.glb'));a.run();bases[condition]=a
        for entry,audit,_ in self.audits.values():
            base=bases[entry['condition']]
            target={m['name']:m for m in audit.doc['meshes']}
            for source_mesh in base.doc['meshes']:
                name=source_mesh['name']
                if name.startswith('roof_'):continue
                self.assertIn(name,target)
                for pa,pb in zip(source_mesh['primitives'],target[name]['primitives']):
                    for attribute in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'):
                        self.assertEqual(base.accessor(pa['attributes'][attribute])[1],audit.accessor(pb['attributes'][attribute])[1],(entry['id'],name,attribute))
                    self.assertEqual(base.accessor(pa['indices'])[1],audit.accessor(pb['indices'])[1])

    def test_render_records_and_eight_decoded_views(self):
        for entry,_,_ in self.audits.values():
            record=json.loads((OUT/('render-'+entry['id']+'.json')).read_text(encoding='utf-8'))
            self.assertEqual(record['model_sha256'],entry['sha256'])
            self.assertEqual({r['view'] for r in record['renders']},{'cobertura','cobertura_detalhe'})
            self.assertEqual(len(record['renders']),2)
            for row in record['renders']:
                path=Path(row['path']);self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),row['sha256'])
                image=Image.open(path);image.load();self.assertEqual(image.size,(1600,820))
                self.assertGreater(len(image.convert('RGB').getcolors(1_500_000)),100)


if __name__=='__main__':unittest.main(verbosity=2)
