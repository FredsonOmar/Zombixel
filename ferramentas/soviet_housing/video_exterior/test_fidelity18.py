"""Review18: only primary canopy concrete/flashing triangle change; image preservation."""
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-18';BASE=OUT/'baseline-review17';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review18_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])
def atlas_index(a):
    m=next(m for m in a.doc['materials'] if m['name']=='blue_green_entrance_metal');s=m['pbrMetallicRoughness']['baseColorTexture'];assert s['texCoord']==1;return a.doc['textures'][s['index']]['source']
def raster(a):
    with Image.open(io.BytesIO(payload(a,atlas_index(a)))) as im:im.load();return im.convert('RGB')
class Canopy18(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT18',condition,str(a.path),sha(a.path),flush=True)
    def test_new_raised_main_and_low_left_canopy_surfaces(self):
        for condition,a,b in self.items:
            geo=h.geometry(a,{'exposed_concrete'})
            heights=[]
            for x,z in ((6.25,5.8),(8.0,5.8),(8.0,4.4)):
                hits=h.ray((x,3.8,z),(0,-1,0),geo);self.assertTrue(hits);heights.append(3.8-hits[0])
            self.assertAlmostEqual(heights[0],3.13,places=4)
            self.assertAlmostEqual(heights[1],3.13+(5.8-4.05)/(6.06-4.05)*.07,places=4)
            self.assertGreater(heights[1]-heights[0],.05)
            self.assertGreater(heights[1]-heights[2],.04)
            # Both original panels still touch the same real underside.
            for x in (6.42,8.58):
                hits=h.ray((x,2.9,5.37),(0,1,0),geo);self.assertTrue(hits);self.assertAlmostEqual(2.9+hits[0],3.02,places=4)
    def test_only_local_concrete_and_edge_triangles_change(self):
        from collections import Counter
        def triangles(obj):
            result=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(i)[1] for k,i in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):
                        tri=tuple(tuple((name,tuple(attrs[name][ids[k+j][0]])) for name in sorted(attrs)) for j in range(3));result[(mesh['name'],tri)]+=1
            return result
        for condition,a,b in self.items:
            now,old=triangles(a),triangles(b);removed=old-now;added=now-old;self.assertTrue(added);self.assertTrue(removed)
            for records in (removed,added):
                for (name,tri),multiplicity in records.items():
                    self.assertIn(name,{'exposed_concrete','weathered_roof_metal'})
                    for point in tri:
                        pos=dict(point)['POSITION'];self.assertTrue(5.86<=pos[0]<=9.15 and 3.014<=pos[1]<=3.36 and 4.04<=pos[2]<=6.10,pos)
            print('CHANGED18',condition,'removed',sum(removed.values()),'added',sum(added.values()),flush=True)
    def test_all_materials30_images_and_tangent_bases(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['materials'],b.doc['materials']);self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(len(a.doc['images']),30)
            for i in range(30):
                self.assertEqual(payload(a,i),payload(b,i))
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
            for name in {m['name'] for m in a.doc['meshes']}-{'exposed_concrete','weathered_roof_metal'}:self.assertEqual(h.shape(a,name),h.shape(b,name))
    def test_local_geometry_shared_between_conditions(self):
        a,b=[r[1] for r in self.items]
        for name in ('exposed_concrete','weathered_roof_metal'):self.assertEqual(h.shape(a,name),h.shape(b,name))
class Scope18(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING18_OUT'};env['HOUSING17_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope18')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING18_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope18_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review18 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),131)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,hsh in protected.items():self.assertEqual(sha(p),hsh)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Canopy18('test_new_raised_main_and_low_left_canopy_surfaces')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Canopy18));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope18));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
