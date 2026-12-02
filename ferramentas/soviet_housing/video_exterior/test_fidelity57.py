"""Combined headfinish57; geometry and otherimages exact53."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-57';BASE=OUT/'baseline-review53';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate-refined'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review57_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish57(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT57',condition,str(a.path),sha(a.path),flush=True)
    def test_bounded_combined_repair_and_pipeline_replay(self):
        import numpy as np
        # Integration oracle: old compositor53 plus the current explicit local
        # treatment. Not independent implementation of the treatment's design.
        path=BASE/'ferramentas/soviet_housing/video_exterior/macro_fields.py';text=path.read_text();anchor="    texture=cached_texture(m,'facade_nonrepeating_exposure_atlas',atlas)";self.assertEqual(text.count(anchor),1)
        text=text.replace(anchor,"    from head_finish57 import apply as final_head57\n    atlas=final_head57(atlas,base,aged)\n"+anchor,1)
        namespace={'__file__':str(path),'__name__':'frozen53_pipeline57'};exec(compile(text,str(path),'exec'),namespace)
        class Sink:
            def __init__(self):self.doc={'materials':[{'pbrMetallicRoughness':{}}]}
            def texture(self,name,image):self.result=np.array(image);return 0
        xs=((np.arange(8192)+.5)*72/8192-27)[None,:];ys=(16.1-(np.arange(2048)+.5)*16.1/2048)[:,None]
        eligible=(xs>6.04)&(xs<8.34)&(ys>8.11)&(ys<8.63)
        for condition,a,b in self.items:
            def pixels(obj,index):
                with Image.open(io.BytesIO(bytes(obj.view(obj.doc['images'][index]['bufferView'])[0]))) as im:im.load();return im.convert('RGB')
            sink=Sink();namespace['wall_atlas'](sink,0,pixels(b,0),condition=='envelhecido');actual=np.array(pixels(a,4));before=np.array(pixels(b,4));changed=np.any(actual!=before,axis=2)
            self.assertTrue(np.array_equal(actual,sink.result));self.assertTrue(np.array_equal(actual[~eligible],before[~eligible]));self.assertGreater(int(changed.sum()),1000)
            self.assertFalse(np.any(changed[~eligible]));self.assertEqual(actual.shape,(2048,8192,3))
            # An edit may alter normal PNG-offset bytes, not normal-map payload.
            print('ATLAS57',condition,'changed_pixels',int(changed.sum()),'eligible',int(eligible.sum()),flush=True)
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
class Scope57(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING57_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate-refined');env['HOUSING57_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review57 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),403)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts57(prior.CandidateChecks):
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
    if BASELINE:return unittest.TestSuite([Finish57('test_bounded_combined_repair_and_pipeline_replay')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish57));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope57));prior.MODELS=MODELS
    tests.addTests((Contacts57 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
