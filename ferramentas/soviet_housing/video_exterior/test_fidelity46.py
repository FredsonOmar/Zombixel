"""Facadegrain46 study: only diffuse/normal/atlas change; geometry exact45."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-46';BASE=OUT/'baseline-review45';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review46_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish46(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT46',condition,str(a.path),sha(a.path),flush=True)
    def test_grain_correlation_changes_beyond_serialization(self):
        import numpy as np
        def corr(a):
            with Image.open(io.BytesIO(bytes(a.view(a.doc['images'][0]['bufferView'])[0]))) as im:im.load();data=np.asarray(im.convert('RGB'),float).mean(2)
            data-=data.mean();return float((data*np.roll(data,8,axis=1)).mean()/(data*data).mean())
        for condition,a,b in self.items:
            before,now=corr(b),corr(a)
            self.assertGreater(now,before+.06);self.assertLess(now,.90)
            print('GRAIN_CORRELATION46',condition,before,now,flush=True)
    def test_only_colour_normal_and_facade_atlas_change(self):
        import numpy as np
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),32)
            payload=lambda obj,i:bytes(obj.view(obj.doc['images'][i]['bufferView'])[0])
            changed=[i for i in range(32) if payload(a,i)!=payload(b,i)];self.assertEqual(changed,[0,3,4])
            for i in range(32):
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load();self.assertGreater(im.width*im.height,0)
            for current,old in zip(a.doc['materials'],b.doc['materials']):
                if current['name']=='exposed_aggregate_facade':current={k:v for k,v in current.items() if k!='extras'};old={k:v for k,v in old.items() if k!='extras'}
                self.assertEqual(current,old)
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials']))
            for key in ('textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            material=next(m for m in a.doc['materials'] if m['name']=='exposed_aggregate_facade')
            self.assertEqual(a.doc['textures'][material['normalTexture']['index']]['source'],3);self.assertEqual(material['normalTexture']['scale'],.85)
            self.assertEqual(a.doc['textures'][material['pbrMetallicRoughness']['baseColorTexture']['index']]['source'],4)
            with Image.open(io.BytesIO(payload(a,3))) as im:im.load();normal=np.asarray(im.convert('RGB'),float)/255*2-1
            self.assertTrue(np.isfinite(normal).all());self.assertTrue((normal[:,:,2]>0).all());np.testing.assert_allclose(np.linalg.norm(normal,axis=2),1,atol=.015,rtol=0)
            self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['degenerate_triangles'],0)
            print('CHANGED_IMAGES46',condition,changed,flush=True)
    def test_geometry_indices_all_attributes_transforms_exact45(self):
        for condition,a,b in self.items:
            for key in ('nodes','meshes','scenes','scene','accessors'):self.assertEqual(a.doc.get(key),b.doc.get(key))
            for item in a.doc['accessors']:
                self.assertEqual(bytes(a.view(item['bufferView'])[0]),bytes(b.view(item['bufferView'])[0]))
    def test_generator_private_rng_and_determinism(self):
        import random
        from aggregate_grain46 import paint
        state=random.getstate();a=Image.new('RGB',(1024,1024),(138,115,83));x=Image.new('L',(1024,1024),72);paint(a,x,True)
        self.assertEqual(random.getstate(),state)
        b=Image.new('RGB',(1024,1024),(138,115,83));y=Image.new('L',(1024,1024),72);paint(b,y,True)
        self.assertEqual(a.tobytes(),b.tobytes());self.assertEqual(x.tobytes(),y.tobytes());self.assertEqual(x.getextrema(),(72,218))
class Scope46(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING46_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING46_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review46 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),339)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish46('test_grain_correlation_changes_beyond_serialization')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish46));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope46));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
