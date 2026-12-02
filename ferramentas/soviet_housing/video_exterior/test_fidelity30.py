"""Review30: facade albedo contrast only; positions/normal/roughness preserved29."""
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-30';BASE=OUT/'baseline-review29';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review30_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])
def atlas_index(a):
    m=next(m for m in a.doc['materials'] if m['name']=='blue_green_entrance_metal');s=m['pbrMetallicRoughness']['baseColorTexture'];assert s['texCoord']==1;return a.doc['textures'][s['index']]['source']
def raster(a):
    with Image.open(io.BytesIO(payload(a,atlas_index(a)))) as im:im.load();return im.convert('RGB')
class Grain30(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT30',condition,str(a.path),sha(a.path),flush=True)
    def test_lower_albedo_contrast_exact_transform(self):
        from facade_contrast30 import apply,FACTOR
        for condition,a,b in self.items:
            with Image.open(io.BytesIO(payload(b,0))) as im:im.load();old=im.convert('RGB')
            with Image.open(io.BytesIO(payload(a,0))) as im:im.load();new=im.convert('RGB')
            np.testing.assert_array_equal(new,apply(old))
            x=np.asarray(old,float);y=np.asarray(new,float)
            np.testing.assert_allclose(y.mean((0,1)),x.mean((0,1)),atol=.51,rtol=0)
            ratio=y.std((0,1))/x.std((0,1));self.assertTrue(np.all(abs(ratio-FACTOR)<.015))
            self.assertLess(float(ratio.max()),.75);print('ALBEDO_CONTRAST30',condition,ratio.tolist(),flush=True)
    def test_all_geometry_corner_attributes_indices_transforms_identical(self):
        for condition,a,b in self.items:
            for key in ('nodes','meshes','scenes','scene','textures','samplers','accessors'):self.assertEqual(a.doc.get(key),b.doc.get(key),(condition,key))
            for accessor in a.doc['accessors']:
                i=accessor['bufferView'];self.assertEqual(bytes(a.view(i)[0]),bytes(b.view(i)[0]),(condition,'geometry bufferView',i))
    def test_material_render_properties_unchanged(self):
        for condition,a,b in self.items:
            for x,y in zip(a.doc['materials'],b.doc['materials']):
                if x['name']=='exposed_aggregate_facade':x={k:v for k,v in x.items() if k!='extras'};y={k:v for k,v in y.items() if k!='extras'}
                self.assertEqual(x,y,(condition,x.get('name')))
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials']))
    def test_only_two_facade_images_changed_and_all31_decode(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),31)
            changed=[i for i in range(31) if payload(a,i)!=payload(b,i)];self.assertEqual(changed,[0,4]);print('CHANGED_IMAGES30',condition,changed,flush=True)
            m=next(m for m in a.doc['materials'] if m['name']=='exposed_aggregate_facade')
            self.assertEqual(a.doc['textures'][m['normalTexture']['index']]['source'],3)
            self.assertEqual(a.doc['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source'],4)
            self.assertEqual(m['pbrMetallicRoughness']['baseColorTexture']['texCoord'],1);self.assertEqual(m['normalTexture'].get('texCoord',0),0)
            for i in range(31):
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load();self.assertGreater(im.width*im.height,0)
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_expected_full_atlas_and_normal_exact29(self):
        from facade_contrast30 import apply
        from macro_fields import wall_atlas
        class Recorder:
            def __init__(self):self.doc={'materials':[{'pbrMetallicRoughness':{}}]};self.images=[]
            def texture(self,name,image):self.images.append(image.copy());return len(self.images)-1
        for condition,a,b in self.items:
            self.assertEqual(payload(a,3),payload(b,3))
            with Image.open(io.BytesIO(payload(b,0))) as im:im.load();old=im.convert('RGB')
            target=Recorder();wall_atlas(target,0,apply(old),condition=='envelhecido')
            with Image.open(io.BytesIO(payload(a,4))) as im:im.load();np.testing.assert_array_equal(im.convert('RGB'),target.images[-1])
class Scope30(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING30_OUT'};env['HOUSING29_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope20')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING30_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope20_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review30 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),223)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,hsh in protected.items():self.assertEqual(sha(p),hsh)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Grain30('test_lower_albedo_contrast_exact_transform')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Grain30));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope30));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
