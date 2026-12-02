"""Final artifact, render linkage and on-open review acceptance assertions."""
import hashlib
import json
import importlib.util
from pathlib import Path
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/workshop-shed'
MODEL = ROOT / 'assets/environment_3d/workshop_shed/galpao_oficina.glb'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_model(path):
    spec = importlib.util.spec_from_file_location('workshop_gable_audit', ROOT/'ferramentas/soviet_housing/validate.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    audit = module.Audit(path)
    audit.run()
    return audit


class DeliveryChecks(unittest.TestCase):
    def test_metadata_and_geometry_audit_match_current_model(self):
        meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        audit = json.loads((OUT/'validation.json').read_text(encoding='utf-8'))
        self.assertEqual(meta['sha256'], sha(MODEL))
        self.assertEqual(audit['asset']['errors'], [])
        self.assertEqual(audit['asset']['statistics']['meshes'], meta['meshes'])
        self.assertEqual(audit['asset']['statistics']['triangles'], meta['triangles'])
        self.assertEqual(audit['asset']['statistics']['degenerate_triangles'], 0)
        self.assertEqual(len(audit['decoded_embedded_images']), 6)

    def test_six_gable_closures_continue_the_wall_material_and_uv_scale(self):
        model = read_model(MODEL)
        gables = [node for node in model.doc['nodes'] if node.get('name','').startswith('Fechamento triangular')]
        self.assertEqual(len(gables), 6)
        for node in gables:
            for primitive in model.doc['meshes'][node['mesh']]['primitives']:
                self.assertEqual(model.doc['materials'][primitive['material']]['name'], 'Alvenaria tijolo envelhecido')
                points = model.accessor(primitive['attributes']['POSITION'])[1]
                normals = model.accessor(primitive['attributes']['NORMAL'])[1]
                uvs = model.accessor(primitive['attributes']['TEXCOORD_0'])[1]
                for p,n,uv in zip(points,normals,uvs):
                    if abs(n[2]) > .99:
                        self.assertAlmostEqual(uv[0], p[0]/2, places=5)
                        self.assertAlmostEqual(uv[1], 1-p[1]/2, places=5)

    def test_material_correction_preserves_all_geometry(self):
        prior = ROOT/'output/workshop-shed/pre-gable-material-correction/assets/environment_3d/workshop_shed/galpao_oficina.glb'
        old,new = read_model(prior),read_model(MODEL)
        self.assertEqual(len(old.doc['meshes']),len(new.doc['meshes']))
        for a,b in zip(old.doc['meshes'],new.doc['meshes']):
            self.assertEqual(a['name'],b['name'])
            for p,q in zip(a['primitives'],b['primitives']):
                for attr in ('POSITION','NORMAL'):
                    self.assertEqual(old.accessor(p['attributes'][attr])[1],new.accessor(q['attributes'][attr])[1])
                self.assertEqual(old.accessor(p['indices'])[1],new.accessor(q['indices'])[1])

    def test_independent_build_is_byte_identical(self):
        result = json.loads((OUT/'validation.json').read_text(encoding='utf-8'))['determinism']
        self.assertEqual(result['status'], 'match')
        self.assertEqual(result['original_sha256'], sha(MODEL))
        self.assertEqual(result['comparison_sha256'], sha(MODEL))

    def test_original_material_sources_are_preserved(self):
        meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
        manifest = json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf-8'))
        maps = {m['path']: m['sha256'] for a in manifest['assets'] for m in a['maps'].values()}
        for item in meta['sources']:
            self.assertEqual(item['sha256'], maps[item['path']])
            self.assertEqual(sha(ROOT/item['path']), item['sha256'])

    def test_four_fresh_renders_belong_to_this_model(self):
        manifest = json.loads((OUT/'render-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['model_sha256'], sha(MODEL))
        self.assertEqual({i['view'] for i in manifest['images']}, {'front_left','front_right','rear','detail'})
        for image in manifest['images']:
            path = ROOT/image['file']
            self.assertEqual(sha(path), image['sha256'])
            with Image.open(path) as decoded:
                decoded.load()
                self.assertEqual(decoded.size, (1400,900))
                self.assertGreater(len(decoded.convert('RGB').getcolors(1_260_001)), 100)

    def test_reimported_geometry_ground_and_front_closure(self):
        report = json.loads((OUT/'reimport-validation.json').read_text(encoding='utf-8'))
        self.assertEqual(report['model_sha256'], sha(MODEL))
        self.assertGreater(report['checks'], 500)
        self.assertEqual(report['failures'], [])
        self.assertAlmostEqual(report['bounds_z_up']['min'][2], 0, places=5)

    def test_actual_launcher_orbit_zoom_and_lifetime(self):
        report = json.loads((OUT/'browser-validation.json').read_text(encoding='utf-8'))
        self.assertTrue(report['orbit'])
        self.assertTrue(report['zoom'])
        self.assertEqual(report['render_errors'], [])
        self.assertEqual([r['mode'] for r in report['results']], ['close','crash','unchanged-reopen'])
        for result in report['results']:
            self.assertEqual(result['sha256'], sha(MODEL))
            self.assertEqual(result['launcher_exit'], 0)
            for key in ('listener_closed','supervisor_closed','browser_closed'):
                self.assertTrue(result[key])


if __name__ == '__main__':
    unittest.main(verbosity=2)
