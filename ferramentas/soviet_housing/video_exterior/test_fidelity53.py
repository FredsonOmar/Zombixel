"""Equipment finish53 only; allgeometry and othermaterial/images exact51."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-53';BASE=OUT/'baseline-review51';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate-final'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review53_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish53(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT53',condition,str(a.path),sha(a.path),flush=True)
    def test_equipment_finish_neutral_pale(self):
        for condition,a,b in self.items:
            mat=next(m for m in a.doc['materials'] if m['name']=='external_equipment_painted_case');pbr=mat['pbrMetallicRoughness']
            tone=(217,216,204) if condition=='envelhecido' else (236,234,224)
            expected=[v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in tone]
            for v,w in zip(pbr['baseColorFactor'][:3],expected):self.assertAlmostEqual(v,w,places=9)
            self.assertEqual(pbr['roughnessFactor'],.88);self.assertNotIn('emissiveFactor',mat)
    def test_all_geometry_and_attributes_exact51(self):
        self.assertEqual(2,len(self.items))
        for condition,a,b in self.items:
            self.assertEqual(a.doc['nodes'],b.doc['nodes']);self.assertEqual(a.doc['meshes'],b.doc['meshes'])
            for key in ('accessors','bufferViews','scenes','scene'):self.assertEqual(a.doc[key],b.doc[key])
            for mesh in a.doc['meshes']:
                for prim in mesh['primitives']:
                    for index in list(prim['attributes'].values())+[prim['indices']]:self.assertEqual(a.accessor(index),b.accessor(index))
            self.assertEqual(a.stats['triangles'],b.stats['triangles']);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
    def test_only_selected_material_changes_images_exact(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials']));changed=[]
            for i,(m,n) in enumerate(zip(a.doc['materials'],b.doc['materials'])):
                if m!=n:
                    changed.append(i);self.assertEqual(m['name'],'external_equipment_painted_case');normal=copy.deepcopy(m)
                    for key in ('baseColorFactor','roughnessFactor'):normal['pbrMetallicRoughness'][key]=n['pbrMetallicRoughness'][key]
                    self.assertEqual(normal,n)
            self.assertEqual(len(changed),1)
            selected=changed[0];count=0
            for mesh in a.doc['meshes']:
                for prim in mesh['primitives']:
                    if prim['material']!=selected:continue
                    count+=len(a.accessor(prim['indices'])[1])//3
                    for x,y,z in a.accessor(prim['attributes']['POSITION'])[1]:self.assertTrue(4.09999<=x<=4.90001 and 4.63999<=y<=5.26001 and 4.49999<=z<=4.99551,(x,y,z))
            self.assertEqual(count,1064) # one case and37 beveled bars,28triangles each
            for key in ('textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),32)
            for i in range(32):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(data,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(data)) as im:im.load()
class Scope53(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING53_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate-final');env['HOUSING53_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review53 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),382)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts53(prior.CandidateChecks):
    def test_sheet_panels_and_canopy_contact(self):
        for condition,a,report in self.items:
            metal=h.geometry(a,{'blue_green_entrance_metal'});concrete=h.geometry(a,{'exposed_concrete'})
            for x in (-16.5,7.5,22.5):
                for side in (-1,1):
                    changed=x==7.5 and side==-1
                    xx=6.23 if changed else x+side*1.08
                    right=x==7.5 and side==1;datum=3.02+(.27*(5.37-4.05)/2.01 if right else 0)
                    origin_y=3.5 if right else 3.08
                    top=h.ray((xx,origin_y,5.37),(0,-1,0),metal);self.assertTrue(top)
                    underside=h.ray((xx,2.9,5.37),(0,1,0),concrete);self.assertTrue(underside)
                    self.assertAlmostEqual(origin_y-top[0],datum,places=4);self.assertAlmostEqual(2.9+underside[0],datum,places=4)
                    ground=h.ray((xx,-.1,5.37),(0,1,0),metal);self.assertTrue(ground);self.assertAlmostEqual(-.1+ground[0],0,places=4)
                    for dx in (-.18,.18):
                        hit=h.ray((xx+dx,1.0,5.7),(0,0,-1),metal);self.assertTrue(hit);self.assertLess(hit[0],.31)
                    origin=5.74 if changed else x+side*1.5
                    hit=h.ray((origin,1.0,4.95),(-side,0,0),metal);self.assertTrue(hit);self.assertAlmostEqual(hit[0],.18,places=4)
def suite():
    if BASELINE:return unittest.TestSuite([Finish53('test_equipment_finish_neutral_pale')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish53));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope53));prior.MODELS=MODELS
    tests.addTests((Contacts53 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
