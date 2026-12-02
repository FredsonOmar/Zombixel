"""One visible pane static authored finish; preserve old geometry and materials31images."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-33';BASE=OUT/'baseline-review32';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review33_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_front_faded_rose_plinth'
class Finish33(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT33',condition,str(a.path),sha(a.path),flush=True)
    def test_single_window_static_hint_and_new_uv(self):
        import numpy as np
        from glazing_hint33 import NAME,OLD,LOW,HIGH,paint,uv
        for condition,a,b in self.items:
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            materials=a.doc['materials'];new=materials[-1];self.assertEqual(new['name'],NAME)
            old=next(m for m in b.doc['materials'] if m['name']==OLD)
            self.assertEqual(materials[:-1],b.doc['materials'])
            p=new['pbrMetallicRoughness'];self.assertEqual(p['baseColorFactor'],[1.,1.,1.,old['pbrMetallicRoughness']['baseColorFactor'][3]])
            self.assertEqual(p['roughnessFactor'],old['pbrMetallicRoughness']['roughnessFactor']);self.assertEqual(p['metallicFactor'],0)
            self.assertEqual(new['alphaMode'],old['alphaMode']);self.assertEqual(p['baseColorTexture']['texCoord'],1)
            self.assertEqual(a.doc['textures'][p['baseColorTexture']['index']]['source'],31)
            newmesh=next(m for m in a.doc['meshes'] if m['name']==NAME);pr=newmesh['primitives'][0]
            self.assertIn('TEXCOORD_1',pr['attributes']);points=a.accessor(pr['attributes']['POSITION'])[1];coords=a.accessor(pr['attributes']['TEXCOORD_1'])[1]
            self.assertEqual(len(a.accessor(pr['indices'])[1]),84)
            for p,q in zip(points,coords):
                self.assertTrue(all(LOW[i]-1e-6<=p[i]<=HIGH[i]+1e-6 for i in range(3)))
                np.testing.assert_allclose(q,uv(p),atol=2e-6,rtol=0)
            row=next(c for c in a.doc['nodes'][0]['extras']['components'] if c['material']==NAME)
            self.assertEqual(row['name'],'glass');self.assertEqual(row['center'],[4.7,5.975,4.15])
    def test_exact_geometry_all_old_attributes_under_material_remap(self):
        from collections import Counter
        from glazing_hint33 import NAME,OLD
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items() if not(mesh['name']==NAME and k=='TEXCOORD_1')};ids=obj.accessor(p['indices'])[1]
                    role=OLD if mesh['name']==NAME else mesh['name']
                    for k in range(0,len(ids),3):rows[(role,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            self.assertEqual(records(a),records(b),condition)
            before=copy.deepcopy(b.doc['nodes'][0]['extras']);after=copy.deepcopy(a.doc['nodes'][0]['extras'])
            count=0
            for c in after['components']:
                if c['material']==NAME:c['material']=OLD;count+=1
            self.assertEqual(count,1);self.assertEqual(before,after)
    def test_old_materials31images_preserved_new_image_decoded_expected(self):
        import numpy as np
        from glazing_hint33 import paint
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['images']),32)
            for i in range(31):self.assertEqual(bytes(a.view(a.doc['images'][i]['bufferView'])[0]),bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
            for i in range(32):
                with Image.open(io.BytesIO(bytes(a.view(a.doc['images'][i]['bufferView'])[0]))) as im:
                    im.load()
                    if i==31:
                        self.assertEqual(im.size,(512,512));np.testing.assert_array_equal(im.convert('RGB'),paint())
                        self.assertGreater(np.asarray(im).std(),20)
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope33(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING33_OUT'};env['HOUSING32_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING33_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review33 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),245)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish33('test_single_window_static_hint_and_new_uv')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish33));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope33));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
