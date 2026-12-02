"""Uppermost visible side44: opaque ribbed cladding; front/hidden side preserved43."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-44';BASE=OUT/'baseline-review43';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review44_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish44(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT44',condition,str(a.path),sha(a.path),flush=True)
    def test_uppermost_visible_side_is_opaque_and_ribbed(self):
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];old=b.doc['nodes'][0]['extras']['components']
            target=lambda c:c['name'] in ('balcony_side_panel','balcony_side_glazing','balcony_side_midpost') and 11.0<c['center'][0]<11.2 and 11.9<c['center'][1]<13.99
            self.assertEqual(len([c for c in old if target(c)]),3)
            self.assertFalse([c for c in comp if target(c)])
            newnames={'upper_reference_opaque_side44','upper_reference_vertical_rib44'}
            self.assertEqual([c for c in comp if c['name'] not in newnames],[c for c in old if not target(c)])
            panel=[c for c in comp if c['name']=='upper_reference_opaque_side44'];self.assertEqual(len(panel),1)
            c=panel[0];self.assertAlmostEqual(c['center'][1]-c['size'][1]/2,11.926,places=7);self.assertAlmostEqual(c['center'][1]+c['size'][1]/2,13.987,places=7)
            self.assertEqual(c['material'],'reference_balcony_white_cladding')
            ribs=sorted([c for c in comp if c['name']=='upper_reference_vertical_rib44'],key=lambda c:c['center'][2]);self.assertEqual(len(ribs),12)
            white=h.geometry(a,{'reference_balcony_white_cladding'})
            for j,c in enumerate(ribs):
                z=4.52+j*.64/11
                self.assertAlmostEqual(c['center'][2],z,places=7)
                self.assertAlmostEqual(c['center'][1]-c['size'][1]/2,11.962,places=7);self.assertAlmostEqual(c['center'][1]+c['size'][1]/2,13.951,places=7)
                hit=h.ray((10.9,12.8,z),(1,0,0),white);self.assertTrue(hit);self.assertAlmostEqual(10.9+hit[0],11.066,places=5)
            hit=h.ray((10.9,12.8,4.52+.32/11),(1,0,0),white);self.assertTrue(hit);self.assertAlmostEqual(10.9+hit[0],11.08,places=5)
            for y in (12.05,12.4,12.8,13.8):self.assertTrue(h.ray((10.9,y,4.7),(1,0,0),white))
    def test_exact_geometry_changes_bounded_to_upper_visible_side(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(mesh['name'],tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertEqual(sum(removed.values()),84);self.assertEqual(sum(added.values()),364)
            for rec in list(removed)+list(added):
                for corner in rec[1]:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(11.06599<=x<=11.16001 and 11.92599<=y<=13.98701 and 4.47999<=z<=5.20001)
            self.assertEqual(a.stats['triangles'],b.stats['triangles']+280)
            print('TRIANGLE_DELTA44',condition,84,364,flush=True)
    def test_materials32_images_exact43(self):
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
class Scope44(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING44_OUT'};env['HOUSING43_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING44_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review44 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),325)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish44('test_uppermost_visible_side_is_opaque_and_ribbed')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish44));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope44));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
