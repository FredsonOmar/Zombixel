"""Review08 full staged verification; the only moving assembly is the primary leaf."""
import importlib.util,json,sys,hashlib,unittest,math
from pathlib import Path
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];ROUND=ROOT/'output/soviet-housing-video-exterior/review-08';MODELS=ROUND/'candidate'
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('review07_helpers08','test_fidelity07.py');helper=old.helper
old.ROUND=ROUND;old.MODELS=MODELS;old.old.previous.window.MODELS=MODELS;old.old.balcony.MODELS=MODELS
pose=load('review08_pose','test_pose08.py');pose.MODELS=MODELS
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Fidelity08(old.Fidelity07):
    @classmethod
    def setUpClass(cls):
        # Do not inherit a setup whose module-global MODELS still points to a
        # prior review. Every shared assertion must consume the review08 files.
        cls.items=[]
        for c in ('conservado','envelhecido'):
            a=helper.Audit(MODELS/('bloco_baixo_video_'+c+'.glb'));report=a.run()
            if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((c,a,report))
    def test_owner_protected_models_and_baseline02(self):
        self.assertEqual(json.loads((ROUND/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        snapshot=json.loads((ROUND/'baseline-review07/snapshot.json').read_text());self.assertEqual(len(snapshot),49)
        for e in snapshot.values():self.assertEqual(sha(e['snapshot']),e['sha256'])
        protected=json.loads((ROUND.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(sha(p),h)
        for n in ('build.py','materials.py','render.py','rooftop.py'):self.assertEqual(sha(ROOT/'ferramentas/soviet_housing'/n),sha(ROUND.parent/'source-before'/n))
        for n in ('finishes.py','macro_fields.py','panel_finish07.py'):
            key='ferramentas/soviet_housing/video_exterior/'+n;self.assertEqual(sha(ROOT/key),snapshot[key]['sha256'])
    def test_body_and_roof02_unchanged(self):
        def payloads(obj):return [hashlib.sha256(bytes(obj.view(x['bufferView'])[0])).hexdigest() for x in obj.doc['images']]
        for c,a,r in self.items:
            before=helper.Audit(ROUND/'baseline-review07/assets/environment_3d/soviet_housing'/a.path.name);self.assertFalse(before.run()['errors'])
            names={m['name'] for m in before.doc['meshes']}
            self.assertEqual(names,{m['name'] for m in a.doc['meshes']})
            for n in names-{'primary_entrance_brown_leaf','galvanized_steel'}:self.assertEqual(helper.shape(a,n),helper.shape(before,n),n)
            def fixed_steel(obj):
                return Counter(helper.geometry(obj,{'galvanized_steel'}))-Counter(pose.moving_hardware(obj))
            self.assertTrue(fixed_steel(a)==fixed_steel(before),'Unrelated steel changed')
            self.assertEqual(payloads(a),payloads(before),'Any embedded image changed')
            self.assertEqual(a.doc['materials'],before.doc['materials'])
    def test_open_leaf_real_triangle_pose_and_clear_side(self):
        # Primary pose covered separately by dense plane, rigid assembly and
        # fixed-box checks. The other two doors must retain the old pose.
        for c,a,r in self.items:
            angle=math.radians(48);axis=(math.cos(angle),0,math.sin(angle));normal=(-math.sin(angle),0,math.cos(angle));geo=helper.geometry(a,{'blue_green_entrance_metal'})
            for x in (-16.5,22.5):
                center=(x-.655+axis[0]*.655,1.865,4.22+axis[2]*.655);origin=tuple(center[i]+normal[i]*.2 for i in range(3));hit=helper.ray(origin,tuple(-v for v in normal),geo)
                self.assertTrue(hit);self.assertAlmostEqual(hit[0],.175,places=4)
            self.assertFalse(a.doc.get('animations'))
    def test_panel_atlas_changes_only_primary_front_sheets(self):
        # This round is pose-only, not another paint revision.
        for c,a,r in self.items:
            before=helper.Audit(ROUND/'baseline-review07/assets/environment_3d/soviet_housing'/a.path.name);before.run()
            def tex(obj):
                m=next(x for x in obj.doc['materials'] if x['name']=='blue_green_entrance_metal');t=m['pbrMetallicRoughness']['baseColorTexture'];self.assertEqual(t['texCoord'],1);image=obj.doc['images'][obj.doc['textures'][t['index']]['source']];return bytes(obj.view(image['bufferView'])[0])
            self.assertEqual(tex(a),tex(before))
    def test_renders_current_hashes_and_baseline02_cameras(self):
        data=json.loads((ROUND/'final/manifest.json').read_text());prior=json.loads((ROUND/'baseline-review07/output/soviet-housing-video-exterior/review-07/final/manifest.json').read_text());after={x['variant']:x for x in data['records']};self.assertEqual(len(after),2)
        for c,a,r in self.items:
            rec=after['video_'+c];self.assertEqual(rec['model_sha256'],sha(a.path));self.assertEqual(len(rec['renders']),5);views={v['view']:v for v in rec['renders']};self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in rec['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load();self.assertEqual(im.size,(576,1024) if v['view']=='hero_vertical' else (1200,760))
            for v in next(x for x in prior['records'] if x['variant']==rec['variant'])['renders']:
                for key in ('camera_xyz','target_xyz','lens_mm'):self.assertEqual(v[key],views[v['view']][key])
def suite(render=True):
    tests=[t for t in unittest.TestLoader().loadTestsFromTestCase(Fidelity08) if render or t._testMethodName!='test_renders_current_hashes_and_baseline02_cameras']
    for cls in (old.old.previous.window.CentralWindow05,old.old.balcony.Balcony06,pose.Pose08):tests.extend(unittest.TestLoader().loadTestsFromTestCase(cls))
    return unittest.TestSuite(tests)
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(suite('--pre-render' not in sys.argv));sys.exit(0 if result.wasSuccessful() else 1)
