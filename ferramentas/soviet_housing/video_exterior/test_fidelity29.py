"""Finer external-equipment cosmetic grille; preserve box/supports and outside geometry."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-29';BASE=OUT/'baseline-review28';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review29_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_front_faded_rose_plinth'
class Finish29(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT29',condition,str(a.path),sha(a.path),flush=True)
    def test_finer_grille_components_and_separation(self):
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];bars=[c for c in comp if c['name']=='external_equipment_grille']
            self.assertEqual(len(bars),37)
            bars.sort(key=lambda c:c['center'][0])
            for j,c in enumerate(bars):
                self.assertAlmostEqual(c['center'][0],4.5-.306+j*.017)
                self.assertEqual(c['center'][1:],[4.95,4.983]);self.assertEqual(c['size'],[.004,.47,.025]);self.assertEqual(c['material'],'external_equipment_painted_case')
            geo=h.geometry(a,{'external_equipment_painted_case'})
            for j in (0,9,18,27,36):
                xx=4.5-.306+j*.017
                self.assertTrue(h.ray((xx,4.95,5.1),(0,0,-1),geo))
                if j<36:self.assertFalse(h.ray((xx+.0085,4.95,5.1),(0,0,-1),[t for t in geo if all(v[2]>4.969 for v in t)]))
            for label in ('external_equipment_case','external_equipment_front_recess','equipment_wall_bracket','equipment_bracket_wall_plate','equipment_mounting_foot'):
                self.assertEqual([c for c in comp if c['name']==label],[c for c in b.doc['nodes'][0]['extras']['components'] if c['name']==label])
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
            if name!='external_equipment_painted_case':return False
            pts=[dict(c)['POSITION'] for c in corners]
            return all(4.1919<=p[0]<=4.8081 and 4.7149<=p[1]<=5.1851 and 4.9704<=p[2]<=4.9956 for p in pts)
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
class Scope29(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING29_OUT'};env['HOUSING28_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING29_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review29 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),216)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish29('test_finer_grille_components_and_separation')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish29));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope29));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
