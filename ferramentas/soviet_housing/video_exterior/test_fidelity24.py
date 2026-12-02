"""Normal response only24: exact document comparison, payload decode and inherited resource checks."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-24';BASE=OUT/'baseline-review23';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review24_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_front_faded_rose_plinth'
class Finish24(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT24',condition,str(a.path),sha(a.path),flush=True)
    def test_nonrepeating_fade_atlas(self):
        import numpy as np
        from plinth_finish24 import paint
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),31)
            for i in range(31):
                new=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);old=bytes(b.view(b.doc['images'][i]['bufferView'])[0])
                with Image.open(io.BytesIO(new)) as im:im.load();pixels=np.asarray(im.convert('RGB'))
                if i==30:
                    self.assertEqual(pixels.shape,(256,2048,3));np.testing.assert_array_equal(pixels,np.asarray(paint(condition=='envelhecido')))
                    self.assertNotEqual(new,old)
                    # Fine adjacent-pixel variation is subordinate to broad fade fields.
                    self.assertLess(float(np.abs(np.diff(pixels.astype(float),axis=1)).mean()),1.5)
                    self.assertGreater(float(pixels[:,:,0].std()),2. if condition=='envelhecido' else .5)
                else:self.assertEqual(new,old)
    def test_only_material_color_uvset_changes(self):
        for condition,a,b in self.items:
            expected=copy.deepcopy(b.doc['materials']);next(m for m in expected if m['name']==NAME)['pbrMetallicRoughness']['baseColorTexture']['texCoord']=1
            self.assertEqual(a.doc['materials'],expected)
            self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(a.doc['samplers'],b.doc['samplers'])
    def test_geometry_and_old_attributes_exact23(self):
        import numpy as np
        from plinth_finish24 import uv
        for condition,a,b in self.items:
            self.assertEqual(a.doc['nodes'],b.doc['nodes']);self.assertEqual(a.doc['scenes'],b.doc['scenes']);self.assertEqual(len(a.doc['meshes']),len(b.doc['meshes']))
            for mesh,prior_mesh in zip(a.doc['meshes'],b.doc['meshes']):
                self.assertEqual(mesh['name'],prior_mesh['name']);self.assertEqual(len(mesh['primitives']),len(prior_mesh['primitives']))
                for p,q in zip(mesh['primitives'],prior_mesh['primitives']):
                    self.assertEqual(p['material'],q['material']);self.assertEqual(a.accessor(p['indices'])[1],b.accessor(q['indices'])[1])
                    for key,index in q['attributes'].items():self.assertEqual(a.accessor(p['attributes'][key])[1],b.accessor(index)[1])
                    if mesh['name']==NAME:
                        self.assertEqual(set(p['attributes'])-set(q['attributes']),{'TEXCOORD_1'})
                        coords=a.accessor(p['attributes']['TEXCOORD_1'])[1];positions=a.accessor(p['attributes']['POSITION'])[1]
                        np.testing.assert_allclose(coords,[uv(pos) for pos in positions],atol=2e-7,rtol=0)
                        self.assertTrue(all(-1e-6<=c<=1.000001 for row in coords for c in row))
                    else:self.assertEqual(set(p['attributes']),set(q['attributes']))
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope24(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING24_OUT'};env['HOUSING23_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope24')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING24_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope24_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review24 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),179)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish24('test_nonrepeating_fade_atlas')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish24));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope24));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
