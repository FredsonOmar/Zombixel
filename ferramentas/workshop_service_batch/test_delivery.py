"""Offline acceptance for three static authored props; no gameplay/engine run."""
import hashlib,importlib.util,json,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/workshop-service-batch';ASSETS=ROOT/'assets/environment_3d/workshop_service_batch'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=read(HERE/'manifest.json');ITEMS=M['items'];builder=load('service_builder_checks',HERE/'build.py');auditor=load('service_auditor_checks',HERE/'audit.py')
class DeliveryChecks(unittest.TestCase):
    def test_three_unique_designs_and_one_static_state_each(self):
        self.assertEqual(len(ITEMS),3);self.assertEqual(len({i['id'] for i in ITEMS}),3)
        self.assertEqual(read(HERE/'ownership.json')['owner'],M['owner'])
        for it in ITEMS:self.assertEqual(read(ASSETS/(it['stem']+'.asset.json'))['id'],it['id'])
    def test_independent_resource_audit_and_interfaces(self):
        for it in ITEMS:
            with self.subTest(id=it['id']):
                p=ASSETS/(it['stem']+'.glb');r=auditor.audit(p);self.assertTrue(r['passed'],r['errors']);self.assertFalse(r['errors']);self.assertEqual(r['sha256'],sha(p));self.assertGreater(r['counts']['triangles'],0);self.assertEqual(r['counts']['tangent_corners'],r['counts']['triangles']*3);self.assertEqual(r['counts']['degenerate_triangles'],0);self.assertTrue(all(c['passed'] and all(c['controls']) for c in r['contacts']));self.assertGreater(len(r['ground_pieces']),0)
    def test_rebuilds_are_byte_identical_and_current_recipe_bound(self):
        r=read(OUT/'determinism.json');self.assertTrue(r['byte_identical']);self.assertEqual(r['builder_sha256'],sha(HERE/'build.py'))
        self.assertEqual({i['id'] for i in r['items']},{i['id'] for i in ITEMS})
        for row in r['items']:
            self.assertEqual(sha(ROOT/row['model']),row['sha256']);self.assertEqual(sha(ROOT/row['rebuild']),row['sha256'])
    def test_original_recipe_provenance_is_preserved_not_rewritten(self):
        archived=OUT/'rebuilds/review1/build-before-tank-tangent-fix.py'
        for it in ITEMS:
            meta=read(ASSETS/(it['stem']+'.asset.json'));self.assertEqual(meta['sources'],[])
            for dep in meta['dependencies']:
                p=ROOT/dep['path'];actual=sha(p)
                if actual!=dep['sha256']:
                    self.assertEqual(dep['path'],'ferramentas/workshop_service_batch/build.py');self.assertEqual(sha(archived),dep['sha256'])
    def test_all_nine_final_reimported_images_decode_and_match(self):
        r=read(OUT/'pixel-review.json');self.assertEqual(len(r['items']),3)
        for row in r['items']:
            self.assertEqual(row['model_sha256'],sha(ROOT/row['model']));self.assertEqual(row['appearance_approval'],'pending user');self.assertEqual({v['view'] for v in row['images']},{'hero','reverse','detail'})
            for v in row['images']:
                p=ROOT/v['file'];self.assertEqual(sha(p),v['sha256']);self.assertTrue(v['inspected'])
                with Image.open(p) as im:im.load();self.assertEqual(im.size,(1200,900))
    def test_real_launcher_all_models_orbit_zoom_close_crash_reopen(self):
        r=read(OUT/'browser-validation.json');self.assertTrue(r['orbit'] and r['zoom']);self.assertEqual(r['errors'],[]);self.assertEqual([v['mode'] for v in r['results']],['close','crash','unchanged-reopen'])
        for run in r['results']:
            self.assertEqual(run['launcher_exit'],0);self.assertTrue(run['listener_closed'] and run['browser_closed'] and run['supervisor_closed']);self.assertEqual({v['id'] for v in run['selected']},{v['id'] for v in ITEMS})
            for v in run['selected']:
                it=next(i for i in ITEMS if i['id']==v['id']);self.assertEqual(v['sha256'],sha(ASSETS/(it['stem']+'.glb')))
                if run['mode']=='close':self.assertEqual(len(v['framings']),4);self.assertTrue(all(f['inside'] and f['corners']>0 for f in v['framings']))
    def test_preflight_default_override_foreign_owner_and_sidecar_guards(self):
        before={it['id']:sha(ASSETS/(it['stem']+'.glb')) for it in ITEMS}
        target=OUT/'rebuilds/preflight-only/fresh.glb';self.assertFalse(target.exists())
        for it in ITEMS:
            with self.assertRaises(FileExistsError):builder.preflight(it['id'])
            _,_,actual=builder.preflight(it['id'],target);self.assertEqual(actual,target.resolve());self.assertFalse(actual.exists())
            with self.assertRaises(ValueError):builder.preflight(it['id'],ROOT/'assets/environment_3d/workshop_shed/forbidden.glb')
        with patch.object(builder.json,'loads',side_effect=[{'asset_id':'workshop_service_batch','owner':'foreign'},M]):
            with self.assertRaises(RuntimeError):builder.preflight(ITEMS[0]['id'],target)
        sidecar=target.with_suffix('.asset.json');original=Path.exists
        with patch.object(Path,'exists',lambda p:True if p==sidecar.resolve() else original(p)):
            with self.assertRaises(FileExistsError):builder.preflight(ITEMS[0]['id'],target)
        self.assertEqual(before,{it['id']:sha(ASSETS/(it['stem']+'.glb')) for it in ITEMS})
    def test_prior_exterior_and_interior_are_still_identical(self):
        protected=[p for p in M['protected'] if '/workshop_shed/' in p['path'] or '/workshop_interior/' in p['path']]
        self.assertEqual(len(protected),2)
        for row in protected:self.assertEqual(sha(ROOT/row['path']),row['sha256'])
    def test_recipe_paths_and_prepared_viewer_do_not_embed_models(self):
        viewer=load('service_viewer_checks',HERE/'review.py');routes,receipt=viewer.prepare();self.assertEqual(len(receipt['models']),3)
        page=routes['/'][0];self.assertNotIn(b'data:model/gltf',page);self.assertNotIn(b'base64,',page)
        self.assertEqual(set(p for p in routes if p.startswith('/models/')),{'/models/'+i['id']+'.glb' for i in ITEMS})
        for row in receipt['models']:
            self.assertEqual(hashlib.sha256(routes['/models/'+row['id']+'.glb'][0]).hexdigest(),row['sha256'])
if __name__=='__main__':unittest.main(verbosity=2)
