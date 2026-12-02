"""Canonical resource delivery gates, separate from Godot and human approval."""
import hashlib,importlib.util,json,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
OUT=ROOT/'output/industrial-cylinder-storage-cage';REV=OUT/'rebuilds/final-gate-v3'
MODEL=ROOT/'assets/environment_3d/industrial_cylinder_storage_cage/abrigo_cilindros.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
class DeliveryChecks(unittest.TestCase):
    def test_canonical_matches_two_fresh_builds_and_sidecar(self):
        digest=sha(MODEL);self.assertEqual(read(MODEL.with_suffix('.asset.json'))['sha256'],digest)
        r=read(REV/'receipt.json');self.assertTrue(r['passed']);self.assertEqual(len(r['runs']),4);self.assertTrue(all(v['exit_code']==0 for v in r['runs']));self.assertEqual(r['model_sha256'],[digest,digest])
        self.assertEqual(r['snapshots']['before'],r['snapshots']['between']);self.assertEqual(r['snapshots']['between'],r['snapshots']['after'])
        for path,d in r['snapshots']['after'].items():self.assertEqual(sha(ROOT/path),d,path)
        for n in (1,2):self.assertEqual((REV/str(n)/'cage.glb').read_bytes(),MODEL.read_bytes())
    def test_independent_canonical_geometry_audit(self):
        spec=importlib.util.spec_from_file_location('cage_delivery_audit',HERE/'audit.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        r=m.audit(MODEL);self.assertTrue(r['passed'],r['errors']);self.assertEqual(r['errors'],[]);self.assertEqual(r['counts']['meshes'],65);self.assertEqual(r['counts']['triangles'],780);self.assertEqual(r['counts']['degenerate_triangles'],0);self.assertEqual(r['sha256'],sha(MODEL))
        self.assertTrue(all(r['specific']['checks'].values()));self.assertTrue(all(r['specific']['negative_controls'].values()));self.assertTrue(all(x['passed'] for x in r['interface_coverage']))
        self.assertTrue(all(not p['penetrates'] for p in r['sat_aabb_candidates']))
    def test_publication_dependencies_and_original_proof(self):
        r=read(OUT/'publication-gate-v1.json');self.assertTrue(r['passed']);self.assertEqual(r['model_sha256'],sha(MODEL));self.assertEqual(r['receipt_sha256'],sha(REV/'receipt.json'))
        for dep,d in r['dependencies'].items():self.assertEqual(sha(ROOT/dep),d,dep)
        for output in r['outputs']:self.assertEqual(sha(Path(output['path'])),output['sha256'])
        for row in r['audits']:self.assertEqual(sha(Path(row['path'])),row['sha256'])
    def test_five_reimported_renders_decode_and_match(self):
        folder=OUT/'render-final-gate-v3';m=read(folder/'render-manifest.json');self.assertEqual(m['model_sha256'],sha(MODEL));self.assertEqual(m['render_script_sha256'],sha(HERE/'render.py'));self.assertEqual({v['name'] for v in m['images']},{'geral','reverso','cobertura','detalhe_grade','apoio'})
        for row in m['images']:
            p=folder/row['file'];self.assertEqual(sha(p),row['sha256'])
            with Image.open(p) as im:im.load();self.assertEqual(im.size,(1200,1200));self.assertIsNotNone(im.getbbox())
    def test_real_launcher_hash_interactions_and_owned_cleanup(self):
        r=read(OUT/'viewer/browser-validation.json');self.assertEqual(r['sha256'],sha(MODEL));self.assertTrue(r['orbit'] and r['zoom'] and r['reset_framing']);self.assertEqual(r['errors'],[]);self.assertEqual([x['mode'] for x in r['results']],['close','crash','unchanged-reopen'])
        for row in r['results']:self.assertEqual(row['launcher_exit'],0);self.assertTrue(row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'])
        self.assertEqual(len(r['results'][0]['views']),4);self.assertTrue(all(x['inside'] and x['corners']==520 for x in r['results'][0]['views']))
    def test_preservation_records_observations_without_restoration(self):
        claim=read(HERE/'ownership.json');self.assertEqual(claim['owner'],'workshop-shed-continuous-cylinder-cage');r=read(OUT/'parent-preservation.json');self.assertEqual(r['baseline_glbs'],len(claim['protected']));self.assertEqual(r['unchanged']+len(r['changed']),r['baseline_glbs'])
        for row in claim['protected']:
            if any(part in row['path'] for part in ['/workshop_shed/','/workshop_interior/','/workshop_service_batch/']):self.assertEqual(sha(ROOT/row['path']),row['sha256'])
    def test_viewer_reuses_canonical_bytes_without_base64(self):
        spec=importlib.util.spec_from_file_location('cage_delivery_viewer',HERE/'review.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);routes,r=m.prepare();self.assertEqual(r['sha256'],sha(MODEL));self.assertEqual(routes['/asset.glb'][0],MODEL.read_bytes());self.assertNotIn(b'base64,',routes['/'][0]);self.assertIn(b'Abrigo de cilindros',routes['/'][0])
if __name__=='__main__':unittest.main(verbosity=2)
