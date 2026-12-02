"""Resource, support and aperture tests; not gameplay or engineering certification."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-gantry-crane'
MODEL=Path(os.environ.get('GANTRY_MODEL',str(OUT/'staging/guindaste_portico.glb')))
spec=importlib.util.spec_from_file_location('_gantry_validation',HERE/'validation.py');validation=importlib.util.module_from_spec(spec);spec.loader.exec_module(validation)


class GantryChecks(unittest.TestCase):
    def test_artifact_integrity(self):
        result=validation.audit.Audit(MODEL).run();self.assertEqual(result['errors'],[]);self.assertEqual(result['metrics']['degenerate_triangles'],0)
        self.assertEqual(len(result['metrics']['images']),3);self.assertTrue(all(i['decoded'] for i in result['metrics']['images']))
        for mesh in validation.audit.load_glb(MODEL)[0]['meshes']:
            for p in mesh['primitives']:self.assertTrue({'POSITION','NORMAL','TANGENT','TEXCOORD_0'}<=p['attributes'].keys())
        (OUT/'validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

    def test_inventory_and_ownership(self):
        meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'));claim=json.loads((HERE/'ownership.json').read_text());result=validation.audit.Audit(MODEL).run()
        self.assertEqual(meta['owner'],claim['owner']);self.assertEqual(meta['id'],claim['asset_id']);self.assertFalse(meta['visual_approval']);self.assertEqual(meta['sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest())
        for key in ('meshes','triangles'):self.assertEqual(meta[key],result['metrics'][key])
        self.assertEqual(meta['recipe_sha256'],hashlib.sha256((HERE/'build.py').read_bytes()).hexdigest())
        for source in meta['sources']:self.assertEqual(source['sha256'],hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest())
        for path,digest in json.loads((OUT/'protected-baseline.json').read_text()).items():self.assertEqual(digest,hashlib.sha256((ROOT/path).read_bytes()).hexdigest())

    def test_independent_uv_basis(self):
        spec=importlib.util.spec_from_file_location('_gantry_tangent_check',ROOT/'ferramentas/loading_dock/check_tangent_basis.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);result=module.check(MODEL)
        self.assertGreater(result['checked_corner_samples'],0)
        for key in ('wrong_t_direction','wrong_w_sign','degenerate_uv_triangles'):self.assertEqual(result[key],0)
        (OUT/'tangent-basis.json').write_text(json.dumps(result,indent=2))

    def test_supports_and_distinct_components(self):
        _,items=validation.extract(MODEL)
        for prefix,count in [('Perna do pórtico',4),('Roda sobre trilho',8),('Cabo suspenso',2),('Gancho aberto',1),('Eixo carrinho',2)]:self.assertEqual(sum(name.startswith(prefix) for name in items),count,prefix)
        for name,item in items.items():
            if name.startswith('Base de trilho'):self.assertAlmostEqual(item['lo'][2],0,places=4)
            if name.startswith('Roda sobre trilho'):self.assertAlmostEqual(item['lo'][2],.40,places=4)
            if name.startswith('Roda carrinho'):self.assertAlmostEqual(item['lo'][2],items['Mesa inferior viga']['hi'][2],places=4)
            if name.startswith('Capitel pórtico'):self.assertAlmostEqual(item['hi'][2],items['Mesa inferior viga']['lo'][2],places=4)
            if name.startswith('Cabo suspenso'):
                self.assertLessEqual(item['lo'][2],items['Bloco inferior talha']['hi'][2]);self.assertGreaterEqual(item['hi'][2],items['Corpo talha']['lo'][2])
        self.assertFalse(any(n.startswith('Cobertura') for n in items))

    def test_hook_open_space_and_observer_control(self):
        _,items=validation.extract(MODEL);alltri=[t for obj in items.values() for t in obj['triangles']]
        samples=[(.55,3.56),(.48,3.54),(.60,3.50),(.75,3.78)]
        for x,z in samples:self.assertIsNone(validation.ray((x,-2,z),(0,1,0),alltri),(x,z))
        hook=items['Gancho aberto']['triangles']
        for x,z in [(.21,3.56),(.55,3.22)]:self.assertIsNotNone(validation.ray((x,-2,z),(0,1,0),hook),(x,z))
        cap=[((.1,-.1,3.1),(1,-.1,3.1),(1,-.1,4)),((.1,-.1,3.1),(1,-.1,4),(.1,-.1,4))]
        for x,z in samples:self.assertIsNotNone(validation.ray((x,-2,z),(0,1,0),alltri+cap))

    def test_render_records(self):
        from PIL import Image
        record=json.loads((OUT/'render-manifest.json').read_text());self.assertEqual(record['model_sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest());self.assertEqual(len(record['images']),4)
        for view in record['images']:
            p=ROOT/view['file'];self.assertEqual(view['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            with Image.open(p) as image:image.load();self.assertEqual(image.size,(1200,820))


if __name__=='__main__':unittest.main(verbosity=2)
