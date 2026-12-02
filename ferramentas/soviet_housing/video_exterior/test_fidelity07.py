"""Review07 candidate checks; local paint/leaf finish, not a new entrance design."""
import importlib.util,json,hashlib,sys,unittest,math,io
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];ROUND=ROOT/'output/soviet-housing-video-exterior/review-07';MODELS=ROUND/'candidate'
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=load('review06_helpers07','test_fidelity06.py');helper=old.helper
old.ROUND=ROUND;old.MODELS=MODELS;old.previous.MODELS=MODELS;old.previous.window.MODELS=MODELS;old.balcony.MODELS=MODELS
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Fidelity07(old.Fidelity06):
    def test_owner_protected_models_and_baseline02(self):
        self.assertEqual(json.loads((ROUND/'production-claim.json').read_text())['owner'],'soviet-housing-conversation-video-exterior')
        snap=json.loads((ROUND/'baseline-review06/snapshot.json').read_text());self.assertEqual(len(snap),45)
        for e in snap.values():self.assertEqual(sha(e['snapshot']),e['sha256'])
        protected=json.loads((ROUND.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,h in protected.items():self.assertEqual(sha(p),h)
        for n in ('build.py','materials.py','render.py','rooftop.py'):self.assertEqual(sha(ROOT/'ferramentas/soviet_housing'/n),sha(ROUND.parent/'source-before'/n))
        key='ferramentas/soviet_housing/video_exterior/finishes.py';self.assertEqual(sha(ROOT/key),snap[key]['sha256'])
    def test_body_and_roof02_unchanged(self):
        def retained(a):
            result=Counter()
            for mesh in a.doc['meshes']:
                for tri in helper.geometry(a,{mesh['name']}):
                    inside=all(5.8<p[0]<9.2 and -.05<p[1]<3.15 and 3.7<p[2]<6.1 for p in tri)
                    if not inside:result[(mesh['name'],tri)]+=1
            return result
        for c,a,r in self.items:
            before=helper.Audit(ROUND/'baseline-review06/assets/environment_3d/soviet_housing'/a.path.name);self.assertFalse(before.run()['errors'])
            self.assertTrue(retained(a)==retained(before),'Geometry outside primary entrance changed')
            for n in ('exposed_aggregate_facade','roof_membrane','roof_service_render','primary_window_glazing_0','primary_window_glazing_1','reference_balcony_blue_panels','reference_balcony_white_cladding'):
                self.assertEqual(helper.shape(a,n),helper.shape(before,n),n)
            # Exactly one embedded payload (the teal base-color atlas) may change.
            def images(obj):return [hashlib.sha256(bytes(obj.view(i['bufferView'])[0])).hexdigest() for i in obj.doc['images']]
            prior=images(before);current=images(a);self.assertEqual(len(prior),len(current));self.assertEqual(sum(x!=y for x,y in zip(prior,current)),1)
    def test_open_leaf_real_triangle_pose_and_clear_side(self):
        for c,a,r in self.items:
            angle=math.radians(48);axis=(math.cos(angle),0,math.sin(angle));normal=(-math.sin(angle),0,math.cos(angle))
            for x in (-16.5,7.5,22.5):
                geo=helper.geometry(a,{'primary_entrance_brown_leaf'} if x==7.5 else {'blue_green_entrance_metal'})
                center=(x-.655+axis[0]*.655,1.865,4.22+axis[2]*.655)
                hit=helper.ray(tuple(center[i]+normal[i]*.2 for i in range(3)),tuple(-v for v in normal),geo)
                self.assertTrue(hit);self.assertAlmostEqual(hit[0],.175,places=4)
                self.assertFalse([h for h in helper.ray((x+.57,1.8,4.4),(0,0,-1),geo) if h<.40])
            self.assertFalse(a.doc.get('animations'))
    def test_primary_leaf_brown_and_no_raised_rectangular_chips(self):
        for c,a,r in self.items:
            mat=next(m for m in a.doc['materials'] if m['name']=='primary_entrance_brown_leaf');rgb=mat['pbrMetallicRoughness']['baseColorFactor']
            self.assertGreater(rgb[0],rgb[1]*1.6);self.assertGreater(rgb[1],rgb[2]);self.assertNotIn('baseColorTexture',mat['pbrMetallicRoughness'])
            geo=helper.geometry(a,{'exposed_undercoat'})
            for tri in geo:self.assertFalse(all(5.8<p[0]<9.2 and 0<p[1]<3.1 and 4<p[2]<5.6 for p in tri))
    def test_panel_atlas_changes_only_primary_front_sheets(self):
        for c,a,r in self.items:
            before=helper.Audit(ROUND/'baseline-review06/assets/environment_3d/soviet_housing'/a.path.name);before.run()
            def raster(obj):
                m=next(m for m in obj.doc['materials'] if m['name']=='blue_green_entrance_metal');tex=m['pbrMetallicRoughness']['baseColorTexture'];self.assertEqual(tex['texCoord'],1)
                im=obj.doc['images'][obj.doc['textures'][tex['index']]['source']];image=Image.open(io.BytesIO(bytes(obj.view(im['bufferView'])[0])));image.load();return np.asarray(image)
            prior=raster(before);current=raster(a);changed=np.any(prior!=current,axis=2);h,w=changed.shape
            self.assertGreater(int(changed.sum()),50)
            self.assertFalse(changed[:,:w//3].any());self.assertFalse(changed[:,2*w//3:].any())
            xs=(np.mod((np.arange(w)+.5)/w*3,1)*3-1.5)[None,:];ys=(3.3-(np.arange(h)+.5)/h*3.3)[:,None]
            allowed=(np.abs(xs)>.85)&(np.abs(xs)<1.31)&(ys<2.94)&(ys>0)
            self.assertFalse((changed&~allowed).any())
    def test_renders_current_hashes_and_baseline02_cameras(self):
        data=json.loads((ROUND/'final/manifest.json').read_text());prior=json.loads((ROUND/'baseline-review06/output/soviet-housing-video-exterior/review-06/final/manifest.json').read_text())
        after={x['variant']:x for x in data['records']};self.assertEqual(len(after),2)
        for c,a,r in self.items:
            rec=after['video_'+c];self.assertEqual(rec['model_sha256'],sha(a.path));self.assertEqual(len(rec['renders']),5)
            views={v['view']:v for v in rec['renders']};self.assertEqual(set(views),{'full','roof','entrada','sacadas','hero_vertical'})
            for v in rec['renders']:
                self.assertEqual(sha(v['path']),v['sha256']);im=Image.open(v['path']);im.load()
            for v in next(x for x in prior['records'] if x['variant']==rec['variant'])['renders']:
                for key in ('camera_xyz','target_xyz','lens_mm'):self.assertEqual(v[key],views[v['view']][key])
def suite(render=True):
    tests=[t for t in unittest.TestLoader().loadTestsFromTestCase(Fidelity07) if render or t._testMethodName!='test_renders_current_hashes_and_baseline02_cameras']
    tests.extend(unittest.TestLoader().loadTestsFromTestCase(old.previous.window.CentralWindow05));tests.extend(unittest.TestLoader().loadTestsFromTestCase(old.balcony.Balcony06));return unittest.TestSuite(tests)
if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(suite('--pre-render' not in sys.argv));sys.exit(0 if result.wasSuccessful() else 1)
