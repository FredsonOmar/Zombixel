"""Review14 central frame assignment, exact surface preservation and scoped safety."""
from collections import Counter
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-14';BASE=OUT/'baseline-review13'
BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review14_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;NEW='primary_window_white_frames';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

# Same geometry test as09, but admit the newly split white material group.
# It samples actual candidate triangles; old .py files are not modified.
class Central14(prior.old.windows.Windows09):
    def test_primary_frames_are_vertical_without_interior_crossbars(self):
        for condition,a in self.items:
            frames=h.geometry(a,{'painted_frames',NEW});glass=h.geometry(a,{'primary_window_glazing_0','primary_window_glazing_1'})
            for floor in range(1,5):
                y=.55+floor*2.7
                for dy in (.95,1.475,2.0):
                    for dx in (-.30,.30):
                        self.assertFalse([t for t in h.ray((7.5+dx,y+dy,4.4),(0,0,-1),frames) if t<.5])
                        self.assertTrue(h.ray((7.5+dx,y+dy,4.4),(0,0,-1),glass))
                    self.assertTrue(h.ray((7.5,y+dy,4.4),(0,0,-1),frames))

class Frames14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                r=item.run()
                if r['errors']:raise AssertionError(r['errors'])
            print('INPUT14',condition,str(a.path),sha(a.path),flush=True);cls.items.append((condition,a,b))
    def test_new_bright_opaque_central_frames(self):
        for condition,a,b in self.items:
            self.assertIn(NEW,{m['name'] for m in a.doc['materials']})
            material=next(m for m in a.doc['materials'] if m['name']==NEW);p=material['pbrMetallicRoughness']
            from materials import rgb
            expected=rgb('ededdf' if condition=='envelhecido' else 'f1f0e8')
            for actual,value in zip(p['baseColorFactor'][:3],expected):self.assertAlmostEqual(actual,value,places=6)
            self.assertEqual(p['baseColorFactor'][3],1)
            self.assertEqual(p['metallicFactor'],0)
            self.assertNotIn('emissiveFactor',material);self.assertNotIn('baseColorTexture',p)
            geometry=h.geometry(a,{NEW});self.assertTrue(geometry)
            self.assertTrue(all(6.84<=p[0]<=8.16 and 3.99<=p[1]<=13.52 and 4.13<=p[2]<=4.48 for t in geometry for p in t))
            selected=[c for c in a.doc['nodes'][0]['extras']['components'] if c['material']==NEW]
            self.assertEqual(len(selected),24)
            self.assertEqual({c['name'] for c in selected},{'horizontal_frame','vertical_frame','window_mullion','window_sill'})
    def test_all_surface_attributes_and_assignment_scope(self):
        def corners(a,rename=False):
            data=Counter()
            for mesh in a.doc['meshes']:
                name='painted_frames' if rename and mesh['name']==NEW else mesh['name']
                for prim in mesh['primitives']:
                    attrs={k:a.accessor(v)[1] for k,v in prim['attributes'].items()};ids=a.accessor(prim['indices'])[1]
                    for start in range(0,len(ids),3):
                        tri=tuple(tuple((k,tuple(attrs[k][ids[start+j][0]])) for k in sorted(attrs)) for j in range(3))
                        data[(name,tri)]+=1
            return data
        for condition,a,b in self.items:
            self.assertEqual(corners(a,True),corners(b),condition)
            old={m['name']:m for m in b.doc['materials']};now={m['name']:m for m in a.doc['materials']}
            self.assertEqual(set(now)-set(old),{NEW})
            for name in old:self.assertEqual(old[name],now[name],name)
            for name in {m['name'] for m in b.doc['meshes']}-{'painted_frames'}:
                self.assertEqual(h.shape(a,name),h.shape(b,name),name)
            for i in range(30):
                before=bytes(b.view(b.doc['images'][i]['bufferView'])[0]);after=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(before,after)
                with Image.open(io.BytesIO(after)) as im:im.load()
            self.assertEqual(len(a.doc['images']),30);self.assertTrue(h.audit_tangent_basis(a)['passed']);self.assertEqual(a.stats['degenerate_triangles'],0)
    def test_output_owner_and_baselines(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING14_OUT'};env['HOUSING13_OUT']='obsolete'
        builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope14')
        self.assertEqual(module['OUT'],OUT/'candidate')
        env['HOUSING14_OUT']=str(OUT/'probe-no-write')
        with patch.dict(os.environ,env,clear=True):override=runpy.run_path(str(builder),run_name='scope14_override')
        self.assertEqual(override['OUT'],OUT/'probe-no-write');self.assertFalse(override['OUT'].exists())
        original=Path.read_text
        def read(path,*args,**kwargs):
            if path==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(path,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review14 owner changed'):module['assert_owned']()
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),96)
        for r in snapshot.values():self.assertEqual(sha(r['snapshot']),r['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)

def suite():
    if BASELINE:return unittest.TestSuite([Frames14('test_new_bright_opaque_central_frames')])
    tests=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(Frames14));prior.MODELS=MODELS
    names=('test_added_wall_apertures_and_f4_baseline','test_full_texture_decode_and_tangent_basis')+prior.INHERITED
    tests.addTests(prior.CandidateChecks(name) for name in names)
    prior.old.windows.MODELS=MODELS;tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Central14))
    for module,cls in ((prior.old.old.old.old.balcony,prior.old.old.old.old.balcony.Balcony06),(prior.old.old.pose,prior.old.old.pose.Pose08)):
        module.MODELS=MODELS;tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
