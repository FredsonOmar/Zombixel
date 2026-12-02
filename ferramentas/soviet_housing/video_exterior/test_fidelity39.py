"""Coherent bay13horizontalspacing and adjacentwallpartition, heights/depth/imagepixels fixed38."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-39';BASE=OUT/'baseline-review38';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review39_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish39(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT39',condition,str(a.path),sha(a.path),flush=True)
    def test_coherent_opening_and_stack_shift(self):
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];old=b.doc['nodes'][0]['extras']['components']
            slabs=[c for c in comp if c['name']=='balcony_slab' and abs(c['center'][0]-12.7)<1e-7];self.assertEqual(len(slabs),4)
            for j,c in enumerate(slabs):
                depth=.78 if j==0 else .72
                self.assertAlmostEqual(c['size'][2],depth,places=7);self.assertAlmostEqual(c['center'][2]-depth/2,4.48,places=7)
                self.assertAlmostEqual(c['center'][1],3.51+j*2.7,places=7);self.assertEqual(c['size'][:2],[2.52,.16])
            panel=next(c for c in comp if c['name']=='low_open_front_panel');self.assertAlmostEqual(panel['center'][0],12.7,places=7);self.assertAlmostEqual(panel['center'][2],5.26,places=7)
            for key in ('balcony_back_window_sill','balcony_back_window','balcony_back_door','balcony_back_door_glass','balcony_back_jamb','balcony_back_header','balcony_door_handle'):
                before=[c for c in old if c['name']==key and 12.2<c['center'][0]<14.8]
                after=[c for c in comp if c['name']==key and 11.4<c['center'][0]<14.0]
                self.assertEqual(len(before),len(after));self.assertTrue(before)
                for p,q in zip(before,after):
                    self.assertAlmostEqual(q['center'][0],p['center'][0]-.8,places=7);self.assertEqual(q['center'][1:],p['center'][1:]);self.assertEqual(q['size'],p['size']);self.assertEqual(q['material'],p['material'])
            walls=[t for t in h.geometry(a,{'exposed_aggregate_facade'}) if all(8.99<p[0]<15.01 and 4.13<p[2]<4.51 for p in t)]
            for f in range(5):
                y=.55+f*2.7+1.7
                for x in ((12.3,12.7,13.1) if f==0 else (11.65,12.7,13.75)):
                    self.assertFalse(h.ray((x,y,4.6),(0,0,-1),walls),(condition,f,x,'newapertureblocked'))
                for x in (10.8,11.1,11.25,14.5):self.assertTrue(h.ray((x,y,4.6),(0,0,-1),walls),(condition,f,x,'wallpartitiongap'))
            for f in (0,1,2):
                y=.55+1.25+f*2.7+1.475
                self.assertFalse(h.ray((9.75,y,4.6),(0,0,-1),walls),'adjacentwindowblocked')
    def test_exact_preservation_outside_two_front_cells(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(mesh['name'],tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        def bounded(rec):return all(8.99<=p[0]<=15.01 and .53<=p[1]<=14.43 and 3.99<=p[2]<=5.9 for p in [dict(c)['POSITION'] for c in rec[1]])
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertTrue(removed and added);self.assertTrue(all(bounded(r) for r in removed));self.assertTrue(all(bounded(r) for r in added))
            self.assertEqual(a.stats['triangles'],b.stats['triangles']);self.assertEqual(sum(removed.values()),sum(added.values()))
            print('TRIANGLE_DELTA38',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_material_pbr32_images_exact38(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials']))
            for m,n in zip(a.doc['materials'],b.doc['materials']):
                mm=copy.deepcopy(m);nn=copy.deepcopy(n)
                if m['name']==NAME:mm.pop('extras');nn.pop('extras')
                self.assertEqual(mm,nn)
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
                        expected=((p[0]-11.53)/2.34 if abs(n[2])>.45 and p[2]>5.219 else .92,(4.25-p[1])/.66)
                        for v,w in zip(q,expected):self.assertAlmostEqual(v,w,places=5)
            self.assertEqual(chosen,84);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope39(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING39_OUT'};env['HOUSING38_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING39_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review39 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),287)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish39('test_coherent_opening_and_stack_shift')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish39));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope39));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
