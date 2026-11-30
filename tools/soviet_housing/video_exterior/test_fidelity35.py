"""One lower-right balcony lowpanel/guard opening, preserve back/slab/other34geometry."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-35';BASE=OUT/'baseline-review34';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review35_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_front_faded_rose_plinth'
class Finish35(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT35',condition,str(a.path),sha(a.path),flush=True)
    def test_low_panel_guard_and_upper_opening(self):
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];priorcomp=b.doc['nodes'][0]['extras']['components']
            self.assertEqual(a.doc['nodes'][0]['extras']['balcony_schedules']['13'],['low_open','timber','blue_white','white'])
            bars=[c for c in comp if c['name']=='low_open_front_baluster'];self.assertEqual(len(bars),11)
            for j,c in enumerate(bars):
                self.assertAlmostEqual(c['center'][0],13.5-2.34*.45+j*2.34*.09)
                self.assertAlmostEqual(c['center'][1],4.45,places=7);self.assertAlmostEqual(c['center'][2],5.78,places=7);self.assertEqual(c['size'],[.022,.40,.025]);self.assertEqual(c['material'],'galvanized_steel')
            panel=next(c for c in comp if c['name']=='low_open_front_panel')
            for value,expected in zip(panel['center'],[13.5,3.92,5.78]):self.assertAlmostEqual(value,expected,places=7)
            self.assertEqual(panel['size'],[2.34,.66,.08]);self.assertEqual(panel['material'],'panel_3')
            geo=[t for mesh in a.doc['meshes'] for t in h.geometry(a,{mesh['name']})]
            # Test front shell alone so the inherited back-wall window is not mistaken for enclosure.
            front=[t for t in geo if all(12.25<p[0]<14.75 and 3.35<p[1]<6.25 and 5.70<p[2]<5.89 for p in t)]
            self.assertTrue(h.ray((13.5,3.92,6.2),(0,0,-1),front))
            self.assertTrue(h.ray((13.5,4.45,6.2),(0,0,-1),front))
            for x in (12.6,13.0,13.5,14.0,14.4):
                for y in (4.9,5.4,5.85):self.assertFalse(h.ray((x,y,6.2),(0,0,-1),front),(condition,x,y))
            for label in ('balcony_slab','balcony_back_window_sill','balcony_back_window','balcony_back_door','balcony_back_door_glass','balcony_back_jamb','balcony_back_header','balcony_door_handle'):
                self.assertEqual([c for c in comp if c['name']==label],[c for c in priorcomp if c['name']==label],label)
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
            name,corners=rec;pts=[dict(c)['POSITION'] for c in corners]
            return all(12.26<=p[0]<=14.74 and 3.48<=p[1]<=6.16 and 4.439<=p[2]<=5.87 for p in pts)
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertTrue(removed and added)
            self.assertTrue(all(bounded(r) for r in removed));self.assertTrue(all(bounded(r) for r in added))
            self.assertEqual(a.stats['triangles']-b.stats['triangles'],sum(added.values())-sum(removed.values()));print('TRIANGLE_DELTA35',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_materials31_images_exact34_and_decode(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['materials'],b.doc['materials']);self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertEqual(len(a.doc['images']),31)
            for i in range(31):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(data,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(data)) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope35(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING35_OUT'};env['HOUSING34_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING35_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review35 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),261)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish35('test_low_panel_guard_and_upper_opening')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish35));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope35));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
