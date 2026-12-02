"""Review22: split local primary painted shell only, preserve old payloads/triangle attributes."""
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-22';BASE=OUT/'baseline-review21';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review22_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])
def atlas_index(a):
    m=next(m for m in a.doc['materials'] if m['name']=='blue_green_entrance_metal');s=m['pbrMetallicRoughness']['baseColorTexture'];assert s['texCoord']==1;return a.doc['textures'][s['index']]['source']
def raster(a):
    with Image.open(io.BytesIO(payload(a,atlas_index(a)))) as im:im.load();return im.convert('RGB')
class Paint22(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT22',condition,str(a.path),sha(a.path),flush=True)
    def test_new_rose_material_on_existing_primary_faces(self):
        from plinth_finish22 import NEW,paint
        for condition,a,b in self.items:
            self.assertIn(NEW,{m['name'] for m in a.doc['materials']})
            material=next(m for m in a.doc['materials'] if m['name']==NEW);old=next(m for m in b.doc['materials'] if m['name']=='painted_red_plinth')
            for key in ('normalTexture',):self.assertEqual(material[key],old[key])
            p=material['pbrMetallicRoughness'];q=old['pbrMetallicRoughness']
            for key in q:
                if key!='baseColorTexture':self.assertEqual(p[key],q[key])
            index=a.doc['textures'][p['baseColorTexture']['index']]['source'];self.assertEqual(index,30)
            with Image.open(io.BytesIO(payload(a,index))) as im:im.load();new=np.asarray(im.convert('RGB'))
            np.testing.assert_array_equal(new,np.asarray(paint(condition=='envelhecido')))
            oldindex=b.doc['textures'][q['baseColorTexture']['index']]['source']
            with Image.open(io.BytesIO(payload(b,oldindex))) as im:oldpixels=np.asarray(im.convert('RGB'),float)
            delta=new.mean((0,1))-oldpixels.mean((0,1));self.assertGreater(float(delta[0]),30);self.assertGreater(float(delta[0]-delta[2]),15)
            geometry=h.geometry(a,{NEW});self.assertTrue(geometry)
            self.assertTrue(all(-.0001<=v[0]<=15.0001 and .5499<=v[1]<=1.8501 and 4.5054<=v[2]<=4.5306 for t in geometry for v in t))
            for x,y in ((4.5,1.6),(10.5,1.6),(6.35,1.6),(8.65,1.6),(1.,.8),(14.,.8)):
                self.assertTrue(h.ray((x,y,4.7),(0,0,-1),geometry))
            self.assertFalse(h.ray((7.5,1.5,4.7),(0,0,-1),geometry))
    def test_exact_corner_attributes_after_material_remap(self):
        from collections import Counter
        from plinth_finish22 import NEW
        def records(obj,remap=False):
            result=Counter()
            for mesh in obj.doc['meshes']:
                name='painted_red_plinth' if remap and mesh['name']==NEW else mesh['name']
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):result[(name,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return result
        for condition,a,b in self.items:self.assertEqual(records(a,True),records(b))
    def test_all_old_materials30_payloads_preserved_and31_decode(self):
        from plinth_finish22 import NEW
        for condition,a,b in self.items:
            old={m['name']:m for m in b.doc['materials']};now={m['name']:m for m in a.doc['materials']};self.assertEqual(set(now)-set(old),{NEW})
            for name in old:self.assertEqual(now[name],old[name],name)
            self.assertEqual(len(a.doc['images']),31)
            for i in range(30):self.assertEqual(payload(a,i),payload(b,i),(condition,i))
            for i in range(31):
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_foundation_and_other_original_surfaces_retained(self):
        for condition,a,b in self.items:
            old=h.geometry(b,{'painted_red_plinth'});now=h.geometry(a,{'painted_red_plinth'})
            # New material can only remove local front-shell faces from the old group.
            self.assertLess(len(now),len(old))
            for x,y,z,direction in ((0,.2,4.7,(0,0,-1)),(-3.,.8,4.7,(0,0,-1)),(27.2,.8,0,(-1,0,0))):
                before=h.ray((x,y,z),direction,old);after=h.ray((x,y,z),direction,now);self.assertEqual(after,before);self.assertTrue(after)
class Scope22(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING22_OUT'};env['HOUSING21_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope22')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING22_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope22_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review22 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),163)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,hsh in protected.items():self.assertEqual(sha(p),hsh)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Paint22('test_new_rose_material_on_existing_primary_faces')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Paint22));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope22));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
