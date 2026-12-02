"""Review15 audit: only an internal-face material assignment may differ from14."""
from collections import Counter
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-15';BASE=OUT/'baseline-review14'
BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review15_prior14',Path(__file__).with_name('test_fidelity14.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;NEW='primary_window_mineral_returns';OLD='exposed_aggregate_facade';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Returns15(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            print('INPUT15',condition,str(a.path),sha(a.path),flush=True);cls.items.append((condition,a,b))
    def test_real_return_surfaces_have_smooth_mineral_material(self):
        for condition,a,b in self.items:
            self.assertIn(NEW,{m['name'] for m in a.doc['materials']})
            material=next(m for m in a.doc['materials'] if m['name']==NEW)
            self.assertNotIn('normalTexture',material);self.assertNotIn('emissiveFactor',material)
            self.assertNotIn('baseColorTexture',material['pbrMetallicRoughness'])
            self.assertGreaterEqual(material['pbrMetallicRoughness']['roughnessFactor'],.90)
            geometry=h.geometry(a,{NEW});self.assertTrue(geometry)
            self.assertTrue(all(6.915<=p[0]<=8.085 and 3.249<=p[1]<=14.051 and 4.139<=p[2]<=4.501 for t in geometry for p in t))
            for floor in range(1,5):
                y=.55+floor*2.7
                # actual surface hits distinguish a return face from a new front ring
                self.assertTrue(h.ray((7.5,y+2.1,4.35),(0,1,0),geometry))
                self.assertTrue(h.ray((7.0,y+1.475,4.35),(-1,0,0),geometry))
                self.assertTrue(h.ray((8.0,y+1.475,4.35),(1,0,0),geometry))
    def test_corner_attributes_and_all_images_preserved(self):
        def records(a,rename=False):
            result=Counter()
            for mesh in a.doc['meshes']:
                name=OLD if rename and mesh['name']==NEW else mesh['name']
                for prim in mesh['primitives']:
                    attrs={k:a.accessor(v)[1] for k,v in prim['attributes'].items()};ids=a.accessor(prim['indices'])[1]
                    for start in range(0,len(ids),3):result[(name,tuple(tuple((k,tuple(attrs[k][ids[start+j][0]])) for k in sorted(attrs)) for j in range(3)))]+=1
            return result
        for condition,a,b in self.items:
            self.assertEqual(records(a,True),records(b))
            old={m['name']:m for m in b.doc['materials']};now={m['name']:m for m in a.doc['materials']}
            self.assertEqual(set(now)-set(old),{NEW})
            for name in old:self.assertEqual(now[name],old[name],name)
            for mesh in b.doc['meshes']:
                if mesh['name']!=OLD:self.assertEqual(h.shape(a,mesh['name']),h.shape(b,mesh['name']))
            self.assertEqual(len(a.doc['images']),30)
            for i in range(30):
                before=bytes(b.view(b.doc['images'][i]['bufferView'])[0]);after=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(before,after)
                with Image.open(io.BytesIO(after)) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_current_output_owner_and_snapshot(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING15_OUT'};env['HOUSING14_OUT']='obsolete-output'
        path=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(path),run_name='scope15')
        self.assertEqual(module['OUT'],OUT/'candidate')
        env['HOUSING15_OUT']=str(OUT/'probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(path),run_name='scope15_override')
        self.assertEqual(over['OUT'],OUT/'probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review15 owner changed'):module['assert_owned']()
        snap=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snap),102)
        for row in snap.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)

def suite():
    if BASELINE:return unittest.TestSuite([Returns15('test_real_return_surfaces_have_smooth_mineral_material')])
    tests=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(Returns15))
    # Existing frame material grouping still valid15; frame-preservation14's comparison
    # with13 is obsolete because15 splits the wall group, so keep only its scope check.
    p=prior.prior;p.MODELS=MODELS
    tests.addTests(p.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline','test_full_texture_decode_and_tangent_basis')+p.INHERITED)
    p.old.windows.MODELS=MODELS;tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(prior.Central14))
    for module,cls in ((p.old.old.old.old.balcony,p.old.old.old.old.balcony.Balcony06),(p.old.old.pose,p.old.old.pose.Pose08)):
        module.MODELS=MODELS;tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
