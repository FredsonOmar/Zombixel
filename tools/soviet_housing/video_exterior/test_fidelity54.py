"""Headrepair opacity54 only; geometry/materials exact53."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-54';BASE=OUT/'baseline-review53';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate-final'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review54_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish54(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT54',condition,str(a.path),sha(a.path),flush=True)
    def test_atlas_exact_repair_contribution_reduction(self):
        import numpy as np
        previous=json.loads((OUT.parent/'review-34/baseline-review32/snapshot.json').read_text())
        for condition,a,b in self.items:
            key='assets/environment_3d/soviet_housing/bloco_baixo_video_'+condition+'.glb';row=previous[key];self.assertEqual(sha(row['snapshot']),row['sha256']);old=h.Audit(Path(row['snapshot']));self.assertFalse(old.run()['errors'])
            def pixels(obj):
                with Image.open(io.BytesIO(bytes(obj.view(obj.doc['images'][4]['bufferView'])[0]))) as im:im.load();return np.array(im.convert('RGB'))
            pre=pixels(old);current=pixels(b);actual=pixels(a);mask=np.any(pre!=current,axis=2)
            expected=np.uint8(np.clip(np.rint(pre.astype(np.float64)+(current.astype(np.float64)-pre)*.55),0,255))
            self.assertTrue(np.array_equal(actual,expected));self.assertTrue(np.array_equal(actual[~mask],current[~mask]));self.assertGreater(int(np.any(actual!=current,axis=2).sum()),1000)
            ys,xs=np.where(mask);wx=(xs+.5)*72/8192-27;wy=16.1-(ys+.5)*16.1/2048
            self.assertTrue(np.all((wx>6)&(wx<8.3)&(wy>8.05)&(wy<8.65)))
            print('ATLAS54',condition,'changed_pixels',int(np.any(actual!=current,axis=2).sum()),'eligible',int(mask.sum()),flush=True)
    def test_all_geometry_and_attributes_exact51(self):
        self.assertEqual(2,len(self.items))
        for condition,a,b in self.items:
            self.assertEqual(a.doc['nodes'],b.doc['nodes']);self.assertEqual(a.doc['meshes'],b.doc['meshes'])
            for key in ('accessors','scenes','scene'):self.assertEqual(a.doc[key],b.doc[key])
            for mesh in a.doc['meshes']:
                for prim in mesh['primitives']:
                    for index in list(prim['attributes'].values())+[prim['indices']]:self.assertEqual(a.accessor(index),b.accessor(index))
            self.assertEqual(a.stats['triangles'],b.stats['triangles']);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_all_materials_and_31_other_images_exact53(self):
        for condition,a,b in self.items:
            for key in ('materials','textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),32)
            for i in range(32):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);before=bytes(b.view(b.doc['images'][i]['bufferView'])[0])
                if i==4:self.assertNotEqual(data,before)
                else:self.assertEqual(data,before)
                with Image.open(io.BytesIO(data)) as im:im.load()
class Scope54(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING54_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate-final');env['HOUSING54_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review54 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),389)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts54(prior.CandidateChecks):
    def test_sheet_panels_and_canopy_contact(self):
        for condition,a,report in self.items:
            metal=h.geometry(a,{'blue_green_entrance_metal'});concrete=h.geometry(a,{'exposed_concrete'})
            for x in (-16.5,7.5,22.5):
                for side in (-1,1):
                    changed=x==7.5 and side==-1
                    xx=6.23 if changed else x+side*1.08
                    right=x==7.5 and side==1;datum=3.02+(.27*(5.37-4.05)/2.01 if right else 0)
                    origin_y=3.5 if right else 3.08
                    top=h.ray((xx,origin_y,5.37),(0,-1,0),metal);self.assertTrue(top)
                    underside=h.ray((xx,2.9,5.37),(0,1,0),concrete);self.assertTrue(underside)
                    self.assertAlmostEqual(origin_y-top[0],datum,places=4);self.assertAlmostEqual(2.9+underside[0],datum,places=4)
                    ground=h.ray((xx,-.1,5.37),(0,1,0),metal);self.assertTrue(ground);self.assertAlmostEqual(-.1+ground[0],0,places=4)
                    for dx in (-.18,.18):
                        hit=h.ray((xx+dx,1.0,5.7),(0,0,-1),metal);self.assertTrue(hit);self.assertLess(hit[0],.31)
                    origin=5.74 if changed else x+side*1.5
                    hit=h.ray((origin,1.0,4.95),(-side,0,0),metal);self.assertTrue(hit);self.assertAlmostEqual(hit[0],.18,places=4)
def suite():
    if BASELINE:return unittest.TestSuite([Finish54('test_atlas_exact_repair_contribution_reduction')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish54));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope54));prior.MODELS=MODELS
    tests.addTests((Contacts54 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
