"""One lower-right lowpanel brown/pale paint; preserve all35geometry/materials/images."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-36';BASE=OUT/'baseline-review35';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review36_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish36(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT36',condition,str(a.path),sha(a.path),flush=True)
    def test_painted_panels_and_preserved_opening(self):
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];priorcomp=b.doc['nodes'][0]['extras']['components']
            self.assertEqual(a.doc['nodes'][0]['extras']['balcony_schedules']['13'],['low_open','timber','blue_white','white'])
            bars=[c for c in comp if c['name']=='low_open_front_baluster'];self.assertEqual(len(bars),11)
            for j,c in enumerate(bars):
                self.assertAlmostEqual(c['center'][0],13.5-2.34*.45+j*2.34*.09)
                self.assertAlmostEqual(c['center'][1],4.45,places=7);self.assertAlmostEqual(c['center'][2],5.78,places=7);self.assertEqual(c['size'],[.022,.40,.025]);self.assertEqual(c['material'],'galvanized_steel')
            panel=next(c for c in comp if c['name']=='low_open_front_panel')
            for value,expected in zip(panel['center'],[13.5,3.92,5.78]):self.assertAlmostEqual(value,expected,places=7)
            self.assertEqual(panel['size'],[2.34,.66,.08]);self.assertEqual(panel['material'],NAME)
            geo=[t for mesh in a.doc['meshes'] for t in h.geometry(a,{mesh['name']})]
            # Test front shell alone so the inherited back-wall window is not mistaken for enclosure.
            front=[t for t in geo if all(12.25<p[0]<14.75 and 3.35<p[1]<6.25 and 5.70<p[2]<5.89 for p in t)]
            self.assertTrue(h.ray((13.5,3.92,6.2),(0,0,-1),front))
            self.assertTrue(h.ray((13.5,4.45,6.2),(0,0,-1),front))
            for x in (12.6,13.0,13.5,14.0,14.4):
                for y in (4.9,5.4,5.85):self.assertFalse(h.ray((x,y,6.2),(0,0,-1),front),(condition,x,y))
            for label in ('balcony_slab','balcony_back_window_sill','balcony_back_window','balcony_back_door','balcony_back_door_glass','balcony_back_jamb','balcony_back_header','balcony_door_handle'):
                self.assertEqual([c for c in comp if c['name']==label],[c for c in priorcomp if c['name']==label],label)
    def test_all_geometry_exact35_and_only_selected_uv1(self):
        from collections import Counter
        def records(obj,remap):
            rows=Counter();chosen=0
            for mesh in obj.doc['meshes']:
                name=mesh['name'];target=name==NAME
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):
                        if target:
                            chosen+=1;self.assertIn('TEXCOORD_1',attrs)
                            for j in range(3):
                                i=ids[k+j][0];x,y,z=attrs['POSITION'][i];n=attrs['NORMAL'][i]
                                self.assertTrue(12.329<=x<=14.671 and 3.589<=y<=4.251 and 4.479<=z<=5.821)
                                expected=((x-12.33)/2.34 if abs(n[2])>.45 and z>5.739 else .92,(4.25-y)/.66)
                                for v,w in zip(attrs['TEXCOORD_1'][i],expected):self.assertAlmostEqual(v,w,places=5)
                        keys=sorted(k for k in attrs if not(target and remap and k=='TEXCOORD_1'))
                        rows[('panel_3' if target and remap else name,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in keys) for j in range(3)))]+=1
            return rows,chosen
        for condition,a,b in self.items:
            now,count=records(a,True);old,_=records(b,False)
            self.assertEqual(count,84);self.assertEqual(now,old)
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            self.assertEqual(a.doc['nodes'][0]['extras']['balcony_schedules'],b.doc['nodes'][0]['extras']['balcony_schedules'])
    def test_old_materials31_images_exact35_and_new_paint(self):
        import numpy as np
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials'])+1)
            self.assertEqual(a.doc['materials'][:-1],b.doc['materials']);self.assertEqual(a.doc['textures'][:-1],b.doc['textures']);self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertEqual(len(a.doc['images']),32)
            for i in range(31):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(data,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(data)) as im:im.load()
            mat=a.doc['materials'][-1];self.assertEqual(mat['name'],NAME)
            old=next(m for m in b.doc['materials'] if m['name']=='panel_3')
            self.assertEqual(mat['pbrMetallicRoughness']['roughnessFactor'],old['pbrMetallicRoughness']['roughnessFactor'])
            self.assertEqual(mat['pbrMetallicRoughness']['baseColorTexture'],{'index':len(a.doc['textures'])-1,'texCoord':1})
            with Image.open(io.BytesIO(bytes(a.view(a.doc['images'][-1]['bufferView'])[0]))) as im:
                im.load();self.assertEqual(im.size,(512,256));rgb=np.asarray(im,dtype=float)
            pale=rgb[:,50:200].mean(axis=(0,1));brown=rgb[:,320:470].mean(axis=(0,1))
            self.assertGreater(float(pale.mean()-brown.mean()),50)
            self.assertGreater(brown[0]-brown[2],30)
            self.assertLess(float(rgb[:,50:200].std(axis=(0,1)).max()),4)
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope36(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING36_OUT'};env['HOUSING35_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING36_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review36 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),269)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish36('test_painted_panels_and_preserved_opening')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish36));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope36));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
