"""Review06 full candidate checks: inherited resource/entry/window checks plus balcony."""
import importlib.util,json,sys,hashlib,unittest
from pathlib import Path
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];ROUND=ROOT/'output/soviet-housing-video-exterior/review-06';MODELS=ROUND/'candidate'
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
previous=load('review05_checks06','test_fidelity05.py');helper=previous.helper
previous.ROUND=ROUND;previous.MODELS=MODELS;previous.window.MODELS=MODELS
balcony=load('review06_balcony','test_balcony06.py');balcony.MODELS=MODELS
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Fidelity06(previous.Fidelity05):
    def test_owner_protected_models_and_baseline02(self):
        self.assertEqual(json.loads((ROUND/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        snap=json.loads((ROUND/'baseline-review05/snapshot.json').read_text());self.assertEqual(len(snap),41)
        for e in snap.values():self.assertEqual(sha(e['snapshot']),e['sha256'])
        protected=json.loads((ROUND.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(sha(p),h)
        for n in ('build.py','materials.py','render.py','rooftop.py'):self.assertEqual(sha(ROOT/'ferramentas/soviet_housing'/n),sha(ROUND.parent/'source-before'/n))
        for n in ('finishes.py','macro_fields.py'):
            key='ferramentas/soviet_housing/video_exterior/'+n;self.assertEqual(sha(ROOT/key),snap[key]['sha256'])
    def test_body_and_roof02_unchanged(self):
        def exterior(obj):
            result=Counter()
            for mesh in obj.doc['meshes']:
                for tri in helper.geometry(obj,{mesh['name']}):
                    # Only this balcony's front/side/back fittings may change.
                    inside=all(12.20<=p[0]<=14.80 and 8.80<=p[1]<=11.75 and 4.20<=p[2]<=5.90 for p in tri)
                    if not inside:result[(mesh['name'],tuple(tuple(round(v,6) for v in p) for p in tri))]+=1
            return result
        for c,a,r in self.items:
            old=helper.Audit(ROUND/'baseline-review05/assets/environment_3d/soviet_housing'/a.path.name);self.assertEqual(old.run()['errors'],[])
            self.assertTrue(exterior(a)==exterior(old),'Geometry outside selected balcony changed')
            for n in ('exposed_aggregate_facade','blue_green_entrance_metal','roof_membrane','roof_service_render'):
                self.assertEqual(helper.shape(a,n),helper.shape(old,n),n)
            imagehash=lambda obj:sorted(hashlib.sha256(bytes(obj.view(i['bufferView'])[0])).hexdigest() for i in obj.doc['images'])
            self.assertEqual(imagehash(a),imagehash(old))
    def test_renders_current_hashes_and_baseline02_cameras(self):
        manifest=json.loads((ROUND/'final/manifest.json').read_text());prior=json.loads((ROUND/'baseline-review05/output/soviet-housing-video-exterior/review-05/final/manifest.json').read_text())
        after={r['variant']:r for r in manifest['records']};before={r['variant']:r for r in prior['records']};self.assertEqual(len(after),2)
        for c,a,r in self.items:
            row=after['video_'+c];self.assertEqual(row['model_sha256'],sha(a.path));self.assertEqual(len(row['renders']),5)
            views={v['view']:v for v in row['renders']};self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in row['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load();self.assertEqual(im.size,(576,1024) if v['view']=='hero_vertical' else (1200,760))
            for old in before['video_'+c]['renders']:
                for field in ('camera_xyz','target_xyz','lens_mm'):self.assertEqual(old[field],views[old['view']][field])
def suite(with_renders=True):
    tests=[t for t in unittest.TestLoader().loadTestsFromTestCase(Fidelity06) if with_renders or t._testMethodName!='test_renders_current_hashes_and_baseline02_cameras']
    tests.extend(unittest.TestLoader().loadTestsFromTestCase(previous.window.CentralWindow05));tests.extend(unittest.TestLoader().loadTestsFromTestCase(balcony.Balcony06));return unittest.TestSuite(tests)
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(suite('--pre-render' not in sys.argv));sys.exit(0 if result.wasSuccessful() else 1)
