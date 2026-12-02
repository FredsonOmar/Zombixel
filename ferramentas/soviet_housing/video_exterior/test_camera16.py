"""Checks of the camera diagnostic, not gameplay or visual acceptance."""
import hashlib,json,math,unittest
from pathlib import Path
import numpy as np
from PIL import Image
import fit_camera16 as fit
ROOT=fit.ROOT;OUT=fit.OUT
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

class Camera16(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f=json.loads((OUT/'camera-fit16-constrained.json').read_text());cls.m=json.loads((OUT/'final/manifest.json').read_text());cls.b=json.loads((OUT/'boards16.json').read_text());cls.world,cls.pixels,cls.central=fit.dataset();cls.p=np.array(cls.f['fitted_parameters'])
    def test_01_frozen_models_recipes_and_prior_evidence(self):
        baseline=json.loads((OUT/'baseline15-hashes.json').read_text());self.assertEqual(len(baseline),117)
        for p,value in baseline.items():self.assertEqual(sha(p),value,p)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
    def test_02_live_source_and_evidence_hashes(self):
        for p,value in self.f['source_hashes'].items():self.assertEqual(sha(ROOT/p),value,p)
        self.assertEqual(sha(OUT/'camera-fit16-constrained.json'),self.m['camera_fit_sha256'])
        self.assertEqual(sha(ROOT/'ferramentas/soviet_housing/render.py'),self.m['renderer_source_sha256'])
        self.assertEqual(sha(ROOT/'ferramentas/soviet_housing/video_exterior/render_view16.py'),self.m['adapter_sha256'])
        for p,value in self.b['input_hashes'].items():self.assertEqual(sha(ROOT/p),value,p)
    def test_03_dataset_and_fit_holdout_partition(self):
        self.assertEqual(self.world.shape,(20,3));self.assertEqual(self.pixels.shape,(20,2))
        np.testing.assert_array_equal(self.world,self.f['world_blender_xyz']);np.testing.assert_array_equal(self.pixels,self.f['manual_pixels'])
        self.assertEqual(self.f['fit_indices'],list(range(12)));self.assertEqual(self.f['withheld_indices'],list(range(12,20)))
    def test_04_numeric_native_projection_parity(self):
        analytical,depth=fit.project(self.p,self.world);self.assertGreater(float(depth.min()),.5)
        for record in self.m['records']:
            native=np.array(record['projection']['fitted_native_pixels']);np.testing.assert_allclose(native,analytical,atol=.002,rtol=0)
            self.assertLess(record['projection']['analytic_native_max_abs_error_pixels'],.002)
            old,_=fit.project(np.array(self.f['old_analytic_parameters']),self.world)
            np.testing.assert_allclose(record['projection']['baseline_native_pixels'],old,atol=.002,rtol=0)
    def test_05_metrics_recomputed_not_quality_claim(self):
        q,_=fit.project(self.p,self.world)
        rmse=lambda a,b:float(np.sqrt(np.mean(np.sum((a-b)**2,axis=1))))
        self.assertAlmostEqual(rmse(q[:12],self.pixels[:12]),self.f['fit_rmse_pixels'],places=10)
        self.assertAlmostEqual(rmse(q[12:],self.pixels[12:]),self.f['withheld_rmse_pixels'],places=10)
        self.assertLess(rmse(q[:12],self.pixels[:12]),6);self.assertLess(rmse(q[12:],self.pixels[12:]),7)
        old=np.array(self.m['records'][0]['projection']['baseline_native_pixels']);self.assertGreater(rmse(old,self.pixels),100)
    def test_06_camera_handedness_height_and_lens(self):
        R=fit.basis(*self.p[3:6]);np.testing.assert_allclose(R@R.T,np.eye(3),atol=1e-12);self.assertAlmostEqual(np.linalg.det(R),1,places=12)
        self.assertGreaterEqual(self.p[2],.8);self.assertLessEqual(self.p[2],2.5)
        self.assertTrue(np.isfinite(self.p).all());self.assertAlmostEqual(math.exp(self.p[6])*36/576,self.f['lens_mm_for_horizontal_sensor'],places=10)
        rejected=json.loads((OUT/'camera-fit16.json').read_text());self.assertLess(rejected['camera_xyz'][2],0)
    def test_07_repeat_fit_determinism(self):
        H=np.array(self.central['fitted_homography']);trials=[]
        for focal in (650.,1000.,1500.,2200.,3500.):
            p,err,_=fit.optimize(fit.initial_from_homography(H,focal),self.world[:12],self.pixels[:12]);trials.append((err,p))
        err,p=min(trials,key=lambda x:x[0]);np.testing.assert_allclose(p,self.p,rtol=0,atol=1e-9);self.assertAlmostEqual(err,self.f['fit_rmse_pixels'],places=10)
    def test_08_projection_synthetic_axes(self):
        p=np.array([0,-10,1,0,0,0,math.log(1000.)]);q,z=fit.project(p,np.array([[0,0,1],[1,0,1],[0,0,2]],float))
        np.testing.assert_allclose(q,[[288,512],[388,512],[288,412]],atol=1e-10);np.testing.assert_allclose(z,[10,10,10])
    def test_09_optimizer_synthetic_known_pose(self):
        truth=np.array([-3,-15,1.5,.5,.22,.015,math.log(1200.)]);world=self.world.copy();world[:,1]+=np.tile([0,.2,.5,-.4],5)
        target,_=fit.project(truth,world);start=truth+np.array([.5,-.7,.1,.01,-.02,.004,.04])
        p,rmse,_=fit.optimize(start,world,target);self.assertLess(rmse,.0001);np.testing.assert_allclose(p,truth,atol=.0001,rtol=0)
    def test_10_rasters_decode_current_models(self):
        self.assertEqual(len(self.m['records']),2);self.assertEqual(len(self.b['boards']),4)
        for r in self.m['records']:
            self.assertEqual(sha(r['model']),r['model_sha256']);self.assertEqual(len(r['renders']),1)
            for v in r['renders']:
                self.assertEqual(sha(v['path']),v['sha256'])
                with Image.open(v['path']) as im:im.load();self.assertEqual(im.size,(576,1024));self.assertGreater(float(np.array(im).std()),10)
        for b in self.b['boards'].values():
            self.assertEqual(sha(b['path']),b['sha256'])
            with Image.open(b['path']) as im:im.load();self.assertEqual(list(im.size),b['dimensions'])
    def test_11_render_finished_no_tracebacks(self):
        for label in ('aged','preserved'):
            text=(OUT/('render-'+label+'.log')).read_text(encoding='utf-8',errors='replace')
            self.assertIn('REFERENCE_CAMERA16_OK',text);self.assertNotIn('Traceback (most recent call last)',text);self.assertNotIn('Error: Python',text)
    def test_12_same_camera_for_both_conditions(self):
        a,b=self.m['records'];self.assertEqual(a['projection'],b['projection'])
        for r in self.m['records']:
            view=r['renders'][0];self.assertEqual(view['sensor_fit'],'HORIZONTAL');self.assertEqual(view['lens_mm'],self.f['lens_mm_for_horizontal_sensor'])
            self.assertEqual(view['camera_xyz'],self.f['camera_xyz'])

if __name__=='__main__':unittest.main(verbosity=2)
