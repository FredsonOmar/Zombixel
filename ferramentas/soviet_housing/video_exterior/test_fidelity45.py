"""Uppermost slab45 charcoal material split; all geometry attributes preserved44."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-45';BASE=OUT/'baseline-review44';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review45_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish45(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT45',condition,str(a.path),sha(a.path),flush=True)
    def test_uppermost_slab_charcoal_assignment_only(self):
        import numpy as np
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];old=b.doc['nodes'][0]['extras']['components']
            target=lambda c:c['name']=='balcony_slab' and abs(c['center'][0]-12.25)<1e-6 and abs(c['center'][1]-11.854)<1e-6
            matches=[c for c in comp if target(c)];self.assertEqual(len(matches),1);self.assertEqual(matches[0]['material'],'uppermost_balcony_dark_slab45')
            expected=copy.deepcopy(old)
            for c in expected:
                if target(c):c['material']='uppermost_balcony_dark_slab45'
            self.assertEqual(comp,expected)
            new=next(m for m in a.doc['materials'] if m['name']=='uppermost_balcony_dark_slab45');pbr=new['pbrMetallicRoughness']
            tone=(36,39,32) if condition=='envelhecido' else (43,46,39)
            expected_color=[v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in tone]
            self.assertTrue(np.allclose(pbr['baseColorFactor'][:3],expected_color,rtol=0,atol=1e-8));self.assertEqual(pbr['metallicFactor'],0);self.assertEqual(pbr['roughnessFactor'],.94)
            self.assertNotIn('baseColorTexture',pbr);self.assertNotIn('normalTexture',new)
            tris=h.geometry(a,{'uppermost_balcony_dark_slab45'});self.assertEqual(len(tris),28)
            points=np.array([p for tri in tris for p in tri]);self.assertTrue(np.allclose(points.min(axis=0),[10.99,11.782,4.48],rtol=0,atol=1e-6));self.assertTrue(np.allclose(points.max(axis=0),[13.51,11.926,5.20],rtol=0,atol=1e-6))
            self.assertTrue(h.ray((12.25,11.854,5.5),(0,0,-1),tris));self.assertFalse(h.ray((12.25,9.424,5.5),(0,0,-1),tris))
    def test_geometry_all_corner_attributes_exact_after_material_role_remap(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    role=obj.doc['materials'][p['material']]['name'];role='exposed_concrete' if role=='uppermost_balcony_dark_slab45' else role
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(role,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            self.assertEqual(records(a),records(b));self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            print('GEOMETRY_EXACT45',condition,a.stats['triangles'],'includingUVs/normals/tangents afterone materialroleremap',flush=True)
    def test_materials32_images_and_old_definitions_exact44(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials'])+1)
            for m,n in zip(a.doc['materials'],b.doc['materials']):
                self.assertEqual(m,n)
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
class Scope45(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING45_OUT'};env['HOUSING44_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING45_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review45 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),332)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish45('test_uppermost_slab_charcoal_assignment_only')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish45));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope45));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
