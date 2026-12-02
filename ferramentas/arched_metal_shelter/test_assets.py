"""Audit staged or published shelter; focused finite geometry tests."""
from pathlib import Path
from collections import Counter
import hashlib
import importlib.util
import json
import os
import unittest
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/arched-metal-shelter';MODEL=Path(os.environ.get('SHELTER_MODEL',str(OUT/'round-a/abrigo_metalico_curvo.glb')))
spec=importlib.util.spec_from_file_location('_shelter_mesh_check',ROOT/'ferramentas/industrial_gantry_crane/validation.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)


class ShelterChecks(unittest.TestCase):
    def test_integrity(self):
        result=v.audit.Audit(MODEL).run();self.assertEqual(result['errors'],[]);self.assertEqual(result['metrics']['degenerate_triangles'],0);self.assertEqual(len(result['metrics']['images']),3);self.assertTrue(all(i['decoded'] for i in result['metrics']['images']))
        for m in v.audit.load_glb(MODEL)[0]['meshes']:
            for p in m['primitives']:self.assertTrue({'POSITION','NORMAL','TANGENT','TEXCOORD_0'}<=p['attributes'].keys())
        (OUT/'validation.json').write_text(json.dumps(result,indent=2))

    def test_metadata_provenance_and_prior_models(self):
        meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'));owner=json.loads((HERE/'ownership.json').read_text());result=v.audit.Audit(MODEL).run()
        self.assertEqual(owner['owner'],meta['owner']);self.assertEqual(owner['asset_id'],meta['id']);self.assertFalse(meta['visual_approval']);self.assertEqual(meta['sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest());self.assertEqual(meta['recipe_sha256'],hashlib.sha256((HERE/'build.py').read_bytes()).hexdigest())
        for key in ('meshes','triangles'):self.assertEqual(meta[key],result['metrics'][key])
        for p,h in json.loads((OUT/'protected-baseline.json').read_text()).items():self.assertEqual(h,hashlib.sha256((ROOT/p).read_bytes()).hexdigest())
        for source in meta['sources']:self.assertEqual(source['sha256'],hashlib.sha256((ROOT/source['path']).read_bytes()).hexdigest())

    def test_independent_tangent_basis(self):
        spec=importlib.util.spec_from_file_location('_shelter_basis_check',ROOT/'ferramentas/loading_dock/check_tangent_basis.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);r=m.check(MODEL)
        for key in ('wrong_t_direction','wrong_w_sign','degenerate_uv_triangles'):self.assertEqual(r[key],0)
        self.assertGreater(r['checked_corner_samples'],0);(OUT/'tangent-basis.json').write_text(json.dumps(r,indent=2))

    def test_shell_closed_and_arches_supported(self):
        _,objects=v.extract(MODEL);shell=objects['Casco curvo ondulado'];edges=Counter();volume=0
        # Weld only the audit copy on a 1e-5m positional grid: UV seams are not holes.
        for a,b,c in shell['triangles']:
            q=[tuple(round(x/1e-5) for x in p) for p in (a,b,c)]
            for x,y in [(q[0],q[1]),(q[1],q[2]),(q[2],q[0])]:edges[tuple(sorted((x,y)))]+=1
            volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
        self.assertEqual(set(edges.values()),{2});self.assertGreater(volume,0)
        arches=[o for n,o in objects.items() if n.startswith('Arco reforço')];self.assertEqual(len(arches),9)
        floor=objects['Fundação contínua'];self.assertAlmostEqual(floor['lo'][2],0,places=5)
        for arch in arches:self.assertAlmostEqual(arch['lo'][2],floor['hi'][2],places=4)

    def test_true_apertures_and_closed_control(self):
        _,objects=v.extract(MODEL);front=[t for n,o in objects.items() if n.startswith('Fechamento frontal') for t in o['triangles']];rear=[t for n,o in objects.items() if n.startswith('Fechamento traseiro') for t in o['triangles']]
        samples=[(x,z) for x in (-.95,0,.95) for z in (.45,1.3,2.25)]
        for x,z in samples:self.assertIsNone(v.ray((x,-6,z),(0,1,0),front))
        for x,z in [(-1.6,1),(1.6,1),(0,2.7)]:self.assertIsNotNone(v.ray((x,-6,z),(0,1,0),front))
        for x in (-2.954,2.954):self.assertIsNotNone(v.ray((x,-6,.225),(0,1,0),front),'Endwall base wedge must be closed')
        for x in (-.6,0,.6):
            for z in (1.3,1.7):self.assertIsNone(v.ray((x,6,z),(0,-1,0),rear))
        cap=[((-1.2,-5,.22),(1.2,-5,.22),(1.2,-5,2.5)),((-1.2,-5,.22),(1.2,-5,2.5),(-1.2,-5,2.5))]
        for x,z in samples:self.assertIsNotNone(v.ray((x,-6,z),(0,1,0),front+cap))

    def test_rear_frame_butt_joints(self):
        _,objects=v.extract(MODEL);pieces=[o for n,o in objects.items() if n.startswith(('Travessa janela','Montante janela','Divisão janela'))]
        for i,a in enumerate(pieces):
            for b in pieces[i+1:]:
                positive=[min(a['hi'][axis],b['hi'][axis])-max(a['lo'][axis],b['lo'][axis]) for axis in range(3)]
                self.assertFalse(all(x>1e-5 for x in positive),positive)

    def test_renders(self):
        from PIL import Image
        record=json.loads((OUT/'render-manifest.json').read_text());self.assertEqual(record['model_sha256'],hashlib.sha256(MODEL.read_bytes()).hexdigest());self.assertEqual(len(record['images']),4)
        for entry in record['images']:
            p=ROOT/entry['file'];self.assertEqual(entry['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
            with Image.open(p) as image:image.load();self.assertEqual(image.size,(1200,820))


if __name__=='__main__':unittest.main(verbosity=2)
