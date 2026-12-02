"""Three visible right-window frame finish/divider/transom layout, preserve outside frames."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-28';BASE=OUT/'baseline-review27';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review28_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_front_faded_rose_plinth'
class Finish28(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT28',condition,str(a.path),sha(a.path),flush=True)
    def test_three_right_frame_and_transom_layouts(self):
        for condition,a,b in self.items:
            frames=h.geometry(a,{'primary_window_white_frames'})
            for f in (0,1,2):
                base=.55+f*2.7+1.25;mid=base+1.475;transom=base+(1.525 if f==0 else 2.065-.37)
                for xx in (9.3025,10.1975,9.67):self.assertTrue(h.ray((xx,mid,4.7),(0,0,-1),frames))
                self.assertFalse(h.ray((9.82,mid,4.7),(0,0,-1),frames))
                self.assertTrue(h.ray((9.46,transom,4.7),(0,0,-1),frames))
                self.assertFalse(h.ray((9.98,transom,4.7),(0,0,-1),frames))
                if f==0:self.assertFalse(h.ray((9.46,base+2.065-.37,4.7),(0,0,-1),frames))
            components=a.doc['nodes'][0]['extras']['components']
            chosen=[c for c in components if c['name']=='window_transom' and 9.2<c.get('center',[0])[0]<10.3 and 1.8<c['center'][1]<10.0]
            self.assertEqual(len(chosen),3)
            for c in chosen:self.assertEqual(c['material'],'primary_window_white_frames')
    def test_exact_preservation_outside_changed_envelopes(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):
                        rows[(mesh['name'],tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        def bounded(rec):
            name,corners=rec
            if name not in ('primary_window_white_frames','painted_frames','old_dark_window_frames'):return False
            pts=[dict(c)['POSITION'] for c in corners]
            return any(all(9.199<=p[0]<=10.301 and abs(p[1]-(.55+f*2.7+1.25+1.475))<=.626 and 4.154<=p[2]<=4.471 for p in pts) for f in (0,1,2))
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertTrue(removed and added)
            self.assertTrue(all(bounded(r) for r in removed));self.assertTrue(all(bounded(r) for r in added))
            self.assertEqual(a.stats['triangles']-b.stats['triangles'],sum(added.values())-sum(removed.values()));print('TRIANGLE_DELTA28',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_materials31_images_exact27_and_decode(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['materials'],b.doc['materials']);self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertEqual(len(a.doc['images']),31)
            for i in range(31):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(data,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(data)) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope28(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING28_OUT'};env['HOUSING27_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING28_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review28 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),209)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish28('test_three_right_frame_and_transom_layouts')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish28));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope28));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
