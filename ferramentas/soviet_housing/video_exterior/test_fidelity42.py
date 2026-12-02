"""Bluewhiteboundary42, base/headerbackfixed41, materials32imagesexact."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-42';BASE=OUT/'baseline-review41';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review42_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish42(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT42',condition,str(a.path),sha(a.path),flush=True)
    def test_blue_panel_boundary_and_retained_datums(self):
        import numpy as np
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];old=b.doc['nodes'][0]['extras']['components']
            panel=next(c for c in comp if c['name']=='balcony_front_panel' and c['material']=='reference_balcony_blue_panels')
            self.assertAlmostEqual(panel['center'][1]-panel['size'][1]/2,9.496,places=7)
            self.assertAlmostEqual(panel['center'][1]+panel['size'][1]/2,10.630,places=7);self.assertAlmostEqual(panel['size'][1],1.134,places=7)
            blue=h.geometry(a,{'reference_balcony_blue_panels'});pts=np.array([p for face in blue for p in face])
            self.assertAlmostEqual(float(pts[:,1].min()),9.496,places=5);self.assertAlmostEqual(float(pts[:,1].max()),10.63,places=5)
            self.assertAlmostEqual(float(pts[:,0].min()),11.08,places=5);self.assertAlmostEqual(float(pts[:,0].max()),13.42,places=5)
            self.assertTrue(h.ray((12.25,10.50,5.5),(0,0,-1),blue),'upperblueareaabsent')
            self.assertFalse(h.ray((12.25,10.75,5.5),(0,0,-1),blue),'bluecrossesexpectedupperedge')
            for key in ('reference_white_side','balcony_front_glazing','balcony_corner_post','balcony_side_midpost','balcony_mullion'):
                picked=[c for c in comp if c['name']==key and 9.49<c['center'][1]<11.56 and 11.0<c['center'][0]<13.5]
                self.assertTrue(picked,key)
                for c in picked:
                    self.assertAlmostEqual(c['center'][1]-c['size'][1]/2,10.63,places=7)
                    self.assertAlmostEqual(c['center'][1]+c['size'][1]/2,11.557,places=7)
            for key in ('balcony_slab','balcony_header','balcony_side_header','balcony_upper_filler','balcony_upper_side_filler','balcony_back_window','balcony_back_door','balcony_back_window_sill','balcony_back_header','wall_pier','sill_wall','lintel_wall'):
                self.assertEqual([c for c in comp if c['name']==key],[c for c in old if c['name']==key],key)
    def test_exact_preservation_outside_blue_white_boundary(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(mesh['name'],tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        def bounded(rec):return all(11.0<=p[0]<=13.5 and 9.49<=p[1]<=11.57 and 4.47<=p[2]<=5.29 for p in [dict(c)['POSITION'] for c in rec[1]])
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertTrue(removed and added);self.assertTrue(all(bounded(r) for r in removed));self.assertTrue(all(bounded(r) for r in added))
            self.assertEqual(a.stats['triangles']-b.stats['triangles'],sum(added.values())-sum(removed.values()))
            print('TRIANGLE_DELTA42',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_materials32_images_exact41(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials']))
            for m,n in zip(a.doc['materials'],b.doc['materials']):
                self.assertEqual(m,n)
            for key in ('textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),32)
            for i in range(32):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(data,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(data)) as im:im.load()
            # NewfrontUV threshold preserves the previous pale-front/brownreturn roles.
            chosen=0
            for mesh in a.doc['meshes']:
                if mesh['name']!=NAME:continue
                for prim in mesh['primitives']:
                    att=prim['attributes'];ps=a.accessor(att['POSITION'])[1];ns=a.accessor(att['NORMAL'])[1];uv=a.accessor(att['TEXCOORD_1'])[1]
                    chosen+=len(a.accessor(prim['indices'])[1])//3
                    for p,n,q in zip(ps,ns,uv):
                        expected=((p[0]-11.08)/2.34 if abs(n[2])>.45 and p[2]>5.219 else .92,(4.43-(14.05+(p[1]-14.05)/.9))/.84)
                        for v,w in zip(q,expected):self.assertAlmostEqual(v,w,places=5)
            self.assertEqual(chosen,84);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope42(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING42_OUT'};env['HOUSING41_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING42_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review42 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),311)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish42('test_blue_panel_boundary_and_retained_datums')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish42));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope42));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
