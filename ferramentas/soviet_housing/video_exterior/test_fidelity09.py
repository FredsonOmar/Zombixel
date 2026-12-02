"""Current review09 acceptance: shorter central windows and preserved prior refinements."""
import importlib.util,json,sys,hashlib,unittest,io
from pathlib import Path
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];ROUND=ROOT/'output/soviet-housing-video-exterior/review-09';MODELS=ROUND/'candidate'
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('review08_helpers09','test_fidelity08.py');helper=old.helper
windows=load('review09_windows','test_windows09.py');windows.MODELS=MODELS
old.pose.MODELS=MODELS;old.old.old.balcony.MODELS=MODELS
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Fidelity09(old.Fidelity08):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(MODELS/('bloco_baixo_video_'+c+'.glb'));r=a.run()
            if r['errors']:raise AssertionError(r['errors'])
            cls.items.append((c,a,r))
    def test_owner_protected_models_and_baseline02(self):
        self.assertEqual(json.loads((ROUND/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        snapshot=json.loads((ROUND/'baseline-review08/snapshot.json').read_text());self.assertEqual(len(snapshot),53)
        for e in snapshot.values():self.assertEqual(sha(e['snapshot']),e['sha256'])
        protected=json.loads((ROUND.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(sha(p),h)
        for n in ('build.py','materials.py','render.py','rooftop.py'):self.assertEqual(sha(ROOT/'ferramentas/soviet_housing'/n),sha(ROUND.parent/'source-before'/n))
        for n in ('finishes.py','panel_finish07.py'):
            key='ferramentas/soviet_housing/video_exterior/'+n;self.assertEqual(sha(ROOT/key),snapshot[key]['sha256'])
    def test_body_and_roof02_unchanged(self):
        def unedited(obj):
            result=Counter()
            for mesh in obj.doc['meshes']:
                for tri in helper.geometry(obj,{mesh['name']}):
                    if not all(6.80<=p[0]<=8.20 and 3.16<=p[1]<=14.06 and 4.04<=p[2]<=4.53 for p in tri):result[(mesh['name'],tri)]+=1
            return result
        for c,a,r in self.items:
            before=helper.Audit(ROUND/'baseline-review08/assets/environment_3d/soviet_housing'/a.path.name);self.assertFalse(before.run()['errors'])
            self.assertTrue(unedited(a)==unedited(before),'Geometry outside primary window strips changed')
            for n in ('primary_entrance_brown_leaf','blue_green_entrance_metal','roof_membrane','roof_service_render','reference_balcony_blue_panels','reference_balcony_white_cladding'):
                self.assertEqual(helper.shape(a,n),helper.shape(before,n),n)
            def payloads(obj):return [sha_bytes(bytes(obj.view(x['bufferView'])[0])) for x in obj.doc['images']]
            previous=payloads(before);current=payloads(a);self.assertEqual(len(current),30);self.assertEqual(sum(x!=y for x,y in zip(previous,current)),1)
    def test_panel_atlas_changes_only_primary_front_sheets(self):
        # This revision must not change the entry paint atlas at all.
        for c,a,r in self.items:
            before=helper.Audit(ROUND/'baseline-review08/assets/environment_3d/soviet_housing'/a.path.name);before.run()
            def atlas(obj):
                m=next(m for m in obj.doc['materials'] if m['name']=='blue_green_entrance_metal');t=m['pbrMetallicRoughness']['baseColorTexture'];im=obj.doc['images'][obj.doc['textures'][t['index']]['source']];return bytes(obj.view(im['bufferView'])[0])
            self.assertEqual(atlas(a),atlas(before))
    def test_reference_fit_and_sensitivity_scope(self):
        fit=json.loads((ROUND/'reference-ratios09.json').read_text());self.assertEqual(len(fit['manual_landmarks_pixels']),12)
        self.assertLess(fit['fitted_free_homography_rmse_pixels'],fit['baseline_free_homography_rmse_pixels'])
        self.assertAlmostEqual(fit['fitted_height'],1.37);self.assertTrue(fit['not_confidence_interval']);self.assertEqual(sha(fit['source']),fit['source_sha256'])
    def test_renders_current_hashes_and_baseline02_cameras(self):
        data=json.loads((ROUND/'final/manifest.json').read_text());prior=json.loads((ROUND/'baseline-review08/output/soviet-housing-video-exterior/review-08/final/manifest.json').read_text());after={r['variant']:r for r in data['records']};self.assertEqual(len(after),2)
        for c,a,r in self.items:
            row=after['video_'+c];self.assertEqual(row['model_sha256'],sha(a.path));self.assertEqual(len(row['renders']),5);views={v['view']:v for v in row['renders']};self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in row['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load();self.assertEqual(im.size,(576,1024) if v['view']=='hero_vertical' else (1200,760))
            for v in next(x for x in prior['records'] if x['variant']==row['variant'])['renders']:
                for key in ('camera_xyz','target_xyz','lens_mm'):self.assertEqual(v[key],views[v['view']][key])
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def suite(render=True):
    tests=[t for t in unittest.TestLoader().loadTestsFromTestCase(Fidelity09) if render or t._testMethodName!='test_renders_current_hashes_and_baseline02_cameras']
    for cls in (windows.Windows09,old.old.old.balcony.Balcony06,old.pose.Pose08):tests.extend(unittest.TestLoader().loadTestsFromTestCase(cls))
    return unittest.TestSuite(tests)
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(suite('--pre-render' not in sys.argv));sys.exit(0 if result.wasSuccessful() else 1)
