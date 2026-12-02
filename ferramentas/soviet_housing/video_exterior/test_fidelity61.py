"""Oneanalyticalheadwallfrontfinish61; allgeometry/cornerattributes andoldresources exact60."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-61';BASE=OUT/'baseline-review60';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review57_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish61(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT61',condition,str(a.path),sha(a.path),flush=True)
    def test_two_headwall_faces_receive_analytical_paint(self):
        import numpy as np
        for condition,a,b in self.items:
            role='primary_headwall_bluegreen61';self.assertIn(role,[m['name'] for m in a.doc['materials']]);material=next(m for m in a.doc['materials'] if m['name']==role);pbr=material['pbrMetallicRoughness']
            tone=(59,103,103) if condition=='envelhecido' else (63,115,115);expected=[v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in tone]
            np.testing.assert_allclose(pbr['baseColorFactor'][:3],expected,rtol=0,atol=1e-8);self.assertEqual(pbr['metallicFactor'],0);self.assertEqual(pbr['roughnessFactor'],.90)
            self.assertNotIn('baseColorTexture',pbr);self.assertNotIn('normalTexture',material);self.assertNotIn('emissiveFactor',material)
            tri=np.array(h.geometry(a,{role}));self.assertEqual(len(tri),2);points=tri.reshape(-1,3);np.testing.assert_allclose(points.min(0),[6.728,2.793,4.5],atol=1e-6,rtol=0);np.testing.assert_allclose(points.max(0),[8.272,3.247,4.5],atol=1e-6,rtol=0)
            for x in (6.8,7.5,8.2):
                self.assertTrue(h.ray((x,2.90,4.70),(0,0,-1),tri));self.assertFalse(h.ray((x,2.68,4.70),(0,0,-1),tri))
            self.assertFalse(h.ray((9.75,2.90,4.70),(0,0,-1),tri));self.assertEqual(a.doc['nodes'][0]['extras'],b.doc['nodes'][0]['extras'])
    def test_geometry_all_corner_attributes_exact_after_one_material_remap(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    role=obj.doc['materials'][p['material']]['name'];role='exposed_aggregate_facade' if role=='primary_headwall_bluegreen61' else role
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(role,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            self.assertEqual(records(a),records(b));self.assertEqual(a.stats['triangles'],b.stats['triangles']);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);print('GEOMETRY_EXACT61',condition,a.stats['triangles'],'allcornerattributesincludingUV0UV1 after2triangleassignmentremap',flush=True)
    def test_old_materials_and33_images_exact60(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['materials'][:-1],b.doc['materials']);self.assertEqual(len(a.doc['materials']),len(b.doc['materials'])+1)
            for key in ('textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as im:im.load()
class Scope61(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING61_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING61_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review61 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),428)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts61(prior.CandidateChecks):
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
    if BASELINE:return unittest.TestSuite([Finish61('test_two_headwall_faces_receive_analytical_paint')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish61));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope61));prior.MODELS=MODELS
    tests.addTests((Contacts61 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
