"""Review31: facade normal facets only; albedo/geometry/roughness preserved30."""
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-31';BASE=OUT/'baseline-review30';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review31_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])
def atlas_index(a):
    m=next(m for m in a.doc['materials'] if m['name']=='blue_green_entrance_metal');s=m['pbrMetallicRoughness']['baseColorTexture'];assert s['texCoord']==1;return a.doc['textures'][s['index']]['source']
def raster(a):
    with Image.open(io.BytesIO(payload(a,atlas_index(a)))) as im:im.load();return im.convert('RGB')
class Grain31(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT31',condition,str(a.path),sha(a.path),flush=True)
    def test_stone_interiors_have_nonflat_normals(self):
        for condition,a,b in self.items:
            with Image.open(io.BytesIO(payload(b,3))) as im:im.load();old=np.asarray(im.convert('RGB'),float)/255*2-1
            with Image.open(io.BytesIO(payload(a,3))) as im:im.load();new=np.asarray(im.convert('RGB'),float)/255*2-1
            self.assertEqual(new.shape,(1024,1024,3));self.assertFalse(np.array_equal(old,new))
            flat=np.linalg.norm(old[:,:,:2],axis=2)<.025
            tilted=np.linalg.norm(new[:,:,:2],axis=2)>.05
            fraction=float((flat&tilted).sum()/flat.sum())
            self.assertGreater(fraction,.02);self.assertTrue(np.isfinite(new).all())
            np.testing.assert_allclose(np.linalg.norm(new,axis=2),1,atol=.015,rtol=0)
            self.assertTrue((new[:,:,2]>0).all());print('NORMAL_INTERIOR31',condition,fraction,flush=True)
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
    def test_only_normal_image_changed_and_all31_decode(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),31)
            changed=[i for i in range(31) if payload(a,i)!=payload(b,i)];self.assertEqual(changed,[3]);print('CHANGED_IMAGES31',condition,changed,flush=True)
            m=next(m for m in a.doc['materials'] if m['name']=='exposed_aggregate_facade')
            self.assertEqual(a.doc['textures'][m['normalTexture']['index']]['source'],3)
            self.assertEqual(a.doc['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source'],4)
            self.assertEqual(m['pbrMetallicRoughness']['baseColorTexture']['texCoord'],1);self.assertEqual(m['normalTexture'].get('texCoord',0),0)
            for i in range(31):
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load();self.assertGreater(im.width*im.height,0)
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_all30_non_normal_images_exact30(self):
        for condition,a,b in self.items:
            for i in range(31):
                if i!=3:self.assertEqual(payload(a,i),payload(b,i),(condition,i))
    def test_facet_math_bounded_deterministic_and_rng_independent(self):
        import random
        from aggregate_relief31 import paint,normal
        polygon=[(8,16),(16,8),(24,16),(16,24)]
        state=random.getstate();im=Image.new('L',(32,32),72)
        paint(im,polygon,(16,16),160,7);self.assertEqual(random.getstate(),state)
        data=np.asarray(im);yy,xx=np.mgrid[:32,:32];inside=abs(xx+.5-16)+abs(yy+.5-16)<=8
        self.assertTrue((data[~inside]==72).all());self.assertGreater(int(data[15,15]),160)
        self.assertGreater(int(data[15,15]),int(data[15,22]));self.assertLessEqual(int(data.max()),186)
        again=Image.new('L',(32,32),72);paint(again,polygon,(16,16),160,7);np.testing.assert_array_equal(im,again)
        big=Image.new('L',(64,32),72);paint(big,[(x+32,y) for x,y in polygon],(48,16),160,7)
        np.testing.assert_array_equal(im,big.crop((32,0,64,32)))
        flat=np.asarray(normal(Image.new('L',(32,32),72)))
        self.assertTrue((flat==np.array([127,127,255],dtype=np.uint8)).all())
class Scope31(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING31_OUT'};env['HOUSING30_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope31')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING31_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope31_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review31 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),231)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,hsh in protected.items():self.assertEqual(sha(p),hsh)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Grain31('test_stone_interiors_have_nonflat_normals')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Grain31));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope31));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
