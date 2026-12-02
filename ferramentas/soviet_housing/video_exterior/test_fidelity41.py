"""Bay13spacing41 coherentaperture/stack, rhythm40/depth/PBR/images fixed."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-41';BASE=OUT/'baseline-review40';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review41_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish41(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT41',condition,str(a.path),sha(a.path),flush=True)
    def test_horizontal_spacing_and_preserved_rhythm(self):
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];old=b.doc['nodes'][0]['extras']['components']
            slabs=[c for c in comp if c['name']=='balcony_slab' and abs(c['center'][0]-12.25)<1e-7];self.assertEqual(len(slabs),4)
            for j,c in enumerate(slabs):
                self.assertAlmostEqual(c['center'][1],14.05+.9*(3.51+j*2.7-14.05),places=7)
                self.assertAlmostEqual(c['size'][1],.144,places=7);self.assertAlmostEqual(c['size'][2],.78 if j==0 else .72,places=7)
                self.assertAlmostEqual(c['center'][2]-c['size'][2]/2,4.48,places=7)
            panel=next(c for c in comp if c['name']=='low_open_front_panel');self.assertAlmostEqual(panel['center'][1],14.05+.9*(4.01-14.05),places=7);self.assertAlmostEqual(panel['size'][1],.756,places=7)
            for key in ('balcony_back_window_sill','balcony_back_window','balcony_back_door','balcony_back_door_glass','balcony_back_jamb','balcony_back_header','balcony_door_handle'):
                before=[c for c in old if c['name']==key and 11.4<c['center'][0]<14.0];after=[c for c in comp if c['name']==key and 10.95<c['center'][0]<13.55]
                self.assertEqual(len(before),len(after));self.assertTrue(before)
                for p,q in zip(before,after):
                    self.assertAlmostEqual(q['center'][0],p['center'][0]-.45,places=7);self.assertEqual(q['center'][1:],p['center'][1:])
                    self.assertEqual(q['size'],p['size']);self.assertEqual(q['material'],p['material'])
            walls=[t for t in h.geometry(a,{'exposed_aggregate_facade'}) if all(8.99<p[0]<15.01 and 4.13<p[2]<4.51 for p in t)]
            for f in range(5):
                yy=.55+f*2.7+1.7;y=14.05+.9*(yy-14.05)
                for x in ((11.85,12.25,12.65) if f==0 else (11.2,12.25,13.3)):self.assertFalse(h.ray((x,y,4.6),(0,0,-1),walls),(condition,f,x,'newapertureblocked'))
            for y in (.8,1.2,1.7):self.assertTrue(h.ray((12.25,y,4.6),(0,0,-1),walls),'bottominfillmissing')
            for y in (4.15,4.35):self.assertTrue(h.ray((12.25,y,4.6),(0,0,-1),walls),'oldapertureunfilled')
            for y in (3.6,3.9):self.assertFalse(h.ray((12.25,y,4.6),(0,0,-1),walls),'raisedgroundwindowblocked')
            for f in (0,1,2):
                yy=.55+1.25+f*2.7+1.475
                self.assertFalse(h.ray((9.75,yy,4.6),(0,0,-1),walls),'neighborblocked')
                for xx in (10.4,10.7,10.8):self.assertTrue(h.ray((xx,yy,4.6),(0,0,-1),walls),'partitiongap')
            for f in range(1,4):
                yy=14.05+.9*(.55+f*2.7+1.5-14.05)
                self.assertTrue(h.ray((14.0,yy,4.6),(0,0,-1),walls),'formeropeningunfilled')
    def test_exact_preservation_outside_front_column(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(mesh['name'],tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        def bounded(rec):return all(8.99<=p[0]<=15.01 and .53<=p[1]<=14.5 and 3.99<=p[2]<=5.9 for p in [dict(c)['POSITION'] for c in rec[1]])
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertTrue(removed and added);self.assertTrue(all(bounded(r) for r in removed));self.assertTrue(all(bounded(r) for r in added))
            self.assertEqual(a.stats['triangles']-b.stats['triangles'],sum(added.values())-sum(removed.values()))
            print('TRIANGLE_DELTA41',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_material_pbr32_images_exact40(self):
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
                        expected=((p[0]-11.08)/2.34 if abs(n[2])>.45 and p[2]>5.219 else .92,(4.43-(14.05+(p[1]-14.05)/.9))/.84)
                        for v,w in zip(q,expected):self.assertAlmostEqual(v,w,places=5)
            self.assertEqual(chosen,84);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope41(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING41_OUT'};env['HOUSING40_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING41_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review41 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),303)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish41('test_horizontal_spacing_and_preserved_rhythm')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish41));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope41));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
