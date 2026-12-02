"""Thinmaincanopyfront64, underside/supports fixed62; oldPBR/images unchanged."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-64';BASE=OUT/'baseline-review62';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review57_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish64(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT64',condition,str(a.path),sha(a.path),flush=True)
    def test_canopy_thin_front_top_and_four_component_coherence(self):
        import numpy as np
        for condition,a,b in self.items:
            concrete=h.geometry(a,{'exposed_concrete'});metal=h.geometry(a,{'weathered_roof_metal'})
            for x in (6.7,7.8,8.95):
                for z in (4.2,5.0,5.95):
                    top=h.ray((x,4,z),(0,-1,0),concrete);bottom=h.ray((x,2.9,z),(0,1,0),concrete);self.assertTrue(top);self.assertTrue(bottom)
                    self.assertAlmostEqual(4-top[0],3.13+.25*(z-4.05)/2.01,places=5);self.assertAlmostEqual(2.9+bottom[0],3.02+.27*(z-4.05)/2.01,places=5)
            top=h.ray((7.845,4,6.075),(0,-1,0),metal);bottom=h.ray((7.845,2.9,6.075),(0,1,0),metal);self.assertTrue(top);self.assertTrue(bottom);self.assertAlmostEqual(4-top[0],3.385,places=5);self.assertAlmostEqual(2.9+bottom[0],3.295,places=5)
            expected=copy.deepcopy(b.doc['nodes'][0]['extras']['components']);count=0
            for c in expected:
                if c['name']=='primary_canopy_main_rise':
                    for v in c['vertices']:
                        if abs(v[1]-(3.13+.34*(v[2]-4.05)/2.01))<1e-8:v[1]-=.09*(v[2]-4.05)/2.01
                    count+=1
                elif c['name'] in ('primary_canopy_junction_sloping_edge','primary_canopy_right_sloping_edge'):
                    for v in c['vertices']:v[1]-=.09*(v[2]-4.05)/2.04
                    count+=1
                elif c['name']=='primary_canopy_front_fascia':c['center'][1]=3.34;c['size'][1]=.09;count+=1
            self.assertEqual(count,4)
            actual=a.doc['nodes'][0]['extras']['components'];self.assertEqual(len(actual),len(expected))
            for got,want in zip(actual,expected):
                self.assertEqual(got.keys(),want.keys())
                for k in got:
                    if k in ('center','size','vertices'):np.testing.assert_allclose(got[k],want[k],rtol=0,atol=1e-12)
                    else:self.assertEqual(got[k],want[k])
    def test_roof_underside_and_fixture_actual_triangles_preserved(self):
        from collections import Counter
        import numpy as np
        def undersides(obj):
            return Counter(t for t in h.geometry(obj,{'exposed_concrete'}) if all(6.59999<=x<=9.09001 and 4.04999<=z<=6.06001 and abs(y-(3.02+.27*(z-4.05)/2.01))<1e-5 for x,y,z in t))
        for condition,a,b in self.items:
            before=undersides(b);self.assertEqual(sum(before.values()),2);self.assertEqual(undersides(a),before)
            for role in ('primary_fixture_muted_unlit51','blue_green_entrance_metal','primary_entrance_brown_leaf','primary_headwall_bluegreen61'):self.assertEqual(h.shape(a,role),h.shape(b,role))
    def test_geometry_difference_bounded_and_old_corner_attributes_elsewhere_exact(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    role=obj.doc['materials'][p['material']]['name'];attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(role,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            old=records(b);new=records(a);removed=old-new;added=new-old;self.assertTrue(removed);self.assertEqual(sum(removed.values()),sum(added.values()))
            roles={'exposed_concrete','weathered_roof_metal'}
            for rec in list(removed)+list(added):
                self.assertIn(rec[0],roles)
                for corner in rec[1]:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(6.559<=x<=9.131 and 3.019<=y<=3.486 and 4.049<=z<=6.091,(condition,x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles']);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);print('TRIANGLE_DELTA64',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_all_materials_and33_images_exact58(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials']))
            for ma,mb in zip(a.doc['materials'],b.doc['materials']):
                if ma['name']=='primary_headwall_bluegreen61':
                    clean=copy.deepcopy(ma);self.assertEqual(clean['extras'].pop('origin_scope61'),mb['extras']['scope']);self.assertIn('right primary pier',clean['extras']['scope']);clean['extras']['scope']=mb['extras']['scope'];self.assertEqual(clean,mb)
                else:self.assertEqual(ma,mb)
            for key in ('textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as im:im.load()
class Scope64(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING64_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING64_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review64 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),447)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts64(prior.CandidateChecks):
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
    if BASELINE:return unittest.TestSuite([Finish64('test_canopy_thin_front_top_and_four_component_coherence')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish64));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope64));prior.MODELS=MODELS
    tests.addTests((Contacts64 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
