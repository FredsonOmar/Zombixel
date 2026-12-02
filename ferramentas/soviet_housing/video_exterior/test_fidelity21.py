"""Review21: primary painted plinth height only; images/materials exact20, openings clear."""
import hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-21';BASE=OUT/'baseline-review20';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review21_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def payload(a,i):return bytes(a.view(a.doc['images'][i]['bufferView'])[0])
def atlas_index(a):
    m=next(m for m in a.doc['materials'] if m['name']=='blue_green_entrance_metal');s=m['pbrMetallicRoughness']['baseColorTexture'];assert s['texCoord']==1;return a.doc['textures'][s['index']]['source']
def raster(a):
    with Image.open(io.BytesIO(payload(a,atlas_index(a)))) as im:im.load();return im.convert('RGB')
class Plinth21(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT21',condition,str(a.path),sha(a.path),flush=True)
    def test_raised_painted_band_surfaces_and_clear_openings(self):
        for condition,a,b in self.items:
            plinth=h.geometry(a,{'painted_red_plinth'});cap=h.geometry(a,{'primary_horizontal_panel_sealant'})
            for x in (4.5,6.35,8.65,10.5):
                hit=h.ray((x,1.6,4.7),(0,0,-1),plinth);self.assertTrue(hit,(condition,x,'new upper band'))
                self.assertAlmostEqual(hit[0],4.7-4.5305,places=4)
                top=h.ray((x,2.6,4.518),(0,-1,0),plinth);self.assertTrue(top);self.assertAlmostEqual(2.6-top[0],1.85,places=4)
                self.assertTrue(h.ray((x,1.85,4.7),(0,0,-1),cap))
            for x,y in ((7.5,1.5),(4.70,2.8),(9.75,2.8),(1.5,1.8),(13.5,1.8)):
                self.assertFalse([v for v in h.ray((x,y,4.7),(0,0,-1),plinth+cap) if v<.8],(condition,x,y,'opening occluded'))
    def test_only_primary_plinth_triangles_change(self):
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
                    self.assertIn(name,{'painted_red_plinth','primary_horizontal_panel_sealant'})
                    for point in tri:
                        pos=dict(point)['POSITION'];self.assertTrue(-.001<=pos[0]<=15.001 and .546<=pos[1]<=1.87 and 4.50<=pos[2]<=4.56,pos)
            print('CHANGED21',condition,'removed',sum(removed.values()),'added',sum(added.values()),flush=True)
    def test_all_materials30_images_and_tangent_bases(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['materials'],b.doc['materials']);self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(len(a.doc['images']),30)
            for i in range(30):
                self.assertEqual(payload(a,i),payload(b,i))
                with Image.open(io.BytesIO(payload(a,i))) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
            for name in {m['name'] for m in a.doc['meshes']}-{'painted_red_plinth','primary_horizontal_panel_sealant'}:self.assertEqual(h.shape(a,name),h.shape(b,name))
    def test_plinth_geometry_shared_between_conditions(self):
        a,b=[r[1] for r in self.items]
        for name in ('painted_red_plinth',):self.assertEqual(h.shape(a,name),h.shape(b,name))
class Scope21(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING21_OUT'};env['HOUSING20_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope21')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING21_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope21_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review21 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),155)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,hsh in protected.items():self.assertEqual(sha(p),hsh)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Plinth21('test_raised_painted_band_surfaces_and_clear_openings')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Plinth21));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope21));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
