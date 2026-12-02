"""Review34: exported local atlas treatment, exact geometry and scoped routing."""
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-34';BASE=OUT/'baseline-review32';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review34_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])
def atlas_index(a):
    m=next(m for m in a.doc['materials'] if m['name']=='exposed_aggregate_facade');s=m['pbrMetallicRoughness']['baseColorTexture'];assert s['texCoord']==1;return a.doc['textures'][s['index']]['source']
def raster(a):
    with Image.open(io.BytesIO(payload(a,atlas_index(a)))) as im:im.load();return im.convert('RGB')
class Finish34(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT34',condition,str(a.path),sha(a.path),flush=True)
    def test_new_bounded_panel_treatment(self):
        from head_repair34 import apply as apply_entry_patina,region
        for condition,a,b in self.items:
            old=raster(b);now=np.asarray(raster(a));before=np.asarray(old);mask=np.any(now!=before,axis=2)
            self.assertGreater(int(mask.sum()),0,'No new treatment pixels')
            expected=np.asarray(apply_entry_patina(old,condition=='envelhecido'));np.testing.assert_array_equal(now,expected)
            box,local=region(old.width,old.height);allowed=np.zeros(mask.shape,dtype=bool);allowed[box[1]:box[3],box[0]:box[2]]=np.asarray(local)>0;self.assertFalse(np.any(mask&~allowed));self.assertLess(int(mask.sum()),mask.size*.002)
            self.assertGreater(int(mask.sum()),1000);print('ATLAS34',condition,'changed',int(mask.sum()),'total',mask.size,'eligible',int(allowed.sum()),flush=True)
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
    def test_only_one_atlas_changed_and_all31_images_decode(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),31);self.assertEqual(atlas_index(a),atlas_index(b));self.assertEqual([i for i in range(31) if payload(a,i)!=payload(b,i)],[atlas_index(a)])
            for i in range(31):
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load();self.assertGreater(im.width*im.height,0)
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_finish_repeatability_excluded_facade_and_returns(self):
        from head_repair34 import apply as apply_entry_patina
        for condition,a,b in self.items:
            image=raster(b);one=apply_entry_patina(image,condition=='envelhecido');two=apply_entry_patina(image,condition=='envelhecido');np.testing.assert_array_equal(one,two)
            before=np.asarray(image);after=np.asarray(one);np.testing.assert_array_equal(before[:,:3700],after[:,:3700]);np.testing.assert_array_equal(before[:,4050:],after[:,4050:])
class Scope34(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING34_OUT'};env['HOUSING32_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope25')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING34_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope25_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review34 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),253)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,hsh in protected.items():self.assertEqual(sha(p),hsh)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish34('test_new_bounded_panel_treatment')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish34));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope34));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
