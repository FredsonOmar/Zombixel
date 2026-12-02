"""Review05 staged acceptance: resources, preservation, sash joins and final captures."""
import importlib.util,json,hashlib,io,sys,unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
ROUND=ROOT/'output/soviet-housing-video-exterior/review-05'
MODELS=ROUND/'candidate'
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
previous=load('review04b_helpers','test_fidelity04b.py');helper=previous.helper
window=load('review05_window_helpers','test_windows05.py');window.MODELS=MODELS
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Fidelity05(previous.FidelityCorrectionChecks):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(MODELS/('bloco_baixo_video_'+c+'.glb'));r=a.run()
            if r['errors']:raise AssertionError(r['errors'])
            cls.items.append((c,a,r))
    def test_owner_protected_models_and_baseline02(self):
        self.assertEqual(json.loads((ROUND/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        snapshot={Path(k).as_posix():v for k,v in json.loads((ROUND/'baseline-review04b/snapshot.json').read_text()).items()};self.assertEqual(len(snapshot),36)
        for entry in snapshot.values():self.assertEqual(sha(entry['snapshot']),entry['sha256'])
        protected=json.loads((ROUND.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(sha(p),h)
        for name in ('build.py','materials.py','render.py','rooftop.py'):
            self.assertEqual(sha(ROOT/'ferramentas/soviet_housing'/name),sha(ROUND.parent/'source-before'/name))
        for name in ('finishes.py','macro_fields.py'):
            key='ferramentas/soviet_housing/video_exterior/'+name
            self.assertEqual(sha(ROOT/key),snapshot[key]['sha256'])
    def test_body_and_roof02_unchanged(self):
        allowed={'painted_frames','old_dark_window_frames','window_glazing','window_glazing_0','window_glazing_1','window_glazing_2','primary_window_glazing_0','primary_window_glazing_1'}
        for c,a,r in self.items:
            old=helper.Audit(ROUND/'baseline-review04b/assets/environment_3d/soviet_housing'/a.path.name);self.assertEqual(old.run()['errors'],[])
            meta=a.doc['nodes'][0]['extras'];self.assertEqual((meta['floors'],meta['facade_bays'],meta['body_width'],meta['body_depth']),(5,18,54,9))
            names={m['name'] for m in old.doc['meshes']}
            for name in names-allowed:self.assertEqual(helper.shape(a,name),helper.shape(old,name),name)
            def payloads(obj):return sorted(hashlib.sha256(bytes(obj.view(im['bufferView'])[0])).hexdigest() for im in obj.doc['images'])
            self.assertEqual(payloads(a),payloads(old),'embedded texture bytes changed')
    def test_neighbor_transoms_stop_at_divider(self):
        for c,a,r in self.items:
            frame=helper.geometry(a,{'painted_frames','old_dark_window_frames'})
            for bay in (10,12):
                x=-25.5+bay*3;split=.07 if bay==12 else 0
                for f in range(5):
                    base=.55+f*2.7;y=base+2.35-.37
                    for offset in (.12,.20,.30):
                        self.assertFalse(helper.ray((x+split+offset,y,4.40),(0,0,-1),frame),(c,bay,f,offset))
                    self.assertTrue(helper.ray((x+split,y,4.40),(0,0,-1),frame))
    def test_local_glazing_is_neutral_low_opacity(self):
        for c,a,r in self.items:
            mats=[m for m in a.doc['materials'] if m['name'].startswith('primary_window_glazing_')]
            self.assertEqual(len(mats),2)
            for m in mats:
                self.assertEqual(m['alphaMode'],'BLEND');p=m['pbrMetallicRoughness'];self.assertLess(p['baseColorFactor'][3],.30)
                self.assertGreaterEqual(p['roughnessFactor'],.27)
                self.assertNotIn('KHR_materials_transmission',m.get('extensions',{}))
    def test_renders_current_hashes_and_baseline02_cameras(self):
        manifest=json.loads((ROUND/'final/manifest.json').read_text());prior=json.loads((ROUND/'baseline-review04b/output/soviet-housing-video-exterior/review-04/final-parent/manifest.json').read_text())
        after={r['variant']:r for r in manifest['records']};before={r['variant']:r for r in prior['records']}
        self.assertEqual(len(after),2)
        for c,a,r in self.items:
            key='video_'+c;record=after[key];self.assertEqual(record['model_sha256'],sha(a.path));views={v['view']:v for v in record['renders']}
            self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in record['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load();self.assertEqual(im.size,(576,1024) if v['view']=='hero_vertical' else (1200,760))
            for old in before[key]['renders']:
                for field in ('camera_xyz','target_xyz','lens_mm'):self.assertEqual(old[field],views[old['view']][field])
def suite(with_renders=True):
    tests=unittest.TestLoader().loadTestsFromTestCase(Fidelity05)
    selected=[t for t in tests if with_renders or t._testMethodName!='test_renders_current_hashes_and_baseline02_cameras']
    selected.extend(unittest.TestLoader().loadTestsFromTestCase(window.CentralWindow05))
    return unittest.TestSuite(selected)
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(suite('--pre-render' not in sys.argv));sys.exit(0 if result.wasSuccessful() else 1)
