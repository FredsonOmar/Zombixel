"""Lowerprimaryhead60 coherently; allothergeometry/materials33images exact58."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-60';BASE=OUT/'baseline-review58';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate-refined'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review57_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish60(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT60',condition,str(a.path),sha(a.path),flush=True)
    def test_primary_head_and_component_coherence(self):
        import numpy as np
        for condition,a,b in self.items:
            leaf=np.array(h.geometry(a,{'primary_entrance_brown_leaf'})).reshape(-1,3);self.assertAlmostEqual(float(leaf[:,1].min()),.75,places=5);self.assertAlmostEqual(float(leaf[:,1].max()),2.71,places=5)
            expected=copy.deepcopy(b.doc['nodes'][0]['extras']['components']);changed=0
            for c in expected:
                name=c['name'];center=c.get('center')
                primary=center is not None and 6.64<center[0]<8.36 and .584<center[1]<3.251 and 3.787<center[2]<4.501
                if name=='entrance_open_leaf' and 6.5<c['hinge'][0]<7.5:
                    c['local_center'][1]-=.105;c['size'][1]-=.21;changed+=1
                elif primary and name=='lintel_wall':c['center'][1]-=.105;c['size'][1]+=.21;changed+=1
                elif primary and name in ('recess','vestibule_backing','vestibule_side_reveal','door_jamb','entrance_teal_jamb'):c['center'][1]-=.105;c['size'][1]-=.21;changed+=1
                elif primary and name in ('vestibule_soffit','door_lintel'):c['center'][1]-=.21;changed+=1
            self.assertEqual(changed,12);actual=a.doc['nodes'][0]['extras']['components'];self.assertEqual(len(actual),len(expected))
            for got,want in zip(actual,expected):
                self.assertEqual(got.keys(),want.keys())
                for k in got:
                    if k in ('center','size','local_center'):np.testing.assert_allclose(got[k],want[k],rtol=0,atol=1e-12)
                    else:self.assertEqual(got[k],want[k])
            aa=copy.deepcopy(a.doc['nodes'][0]['extras']);bb=copy.deepcopy(b.doc['nodes'][0]['extras']);aa.pop('components');bb.pop('components');self.assertEqual(aa,bb)
    def test_opening_closure_frame_and_leaf_clearance(self):
        import math
        for condition,a,b in self.items:
            wall=h.geometry(a,{'exposed_aggregate_facade'});steel=h.geometry(a,{'galvanized_steel'});leaf=h.geometry(a,{'primary_entrance_brown_leaf'})
            # New head atY2.79: wall must fillabove and oldheadmustnotleavehole.
            for x in (6.80,7.5,8.20):
                for y in (2.83,2.90,3.10):
                    hits=h.ray((x,y,4.70),(0,0,-1),wall);self.assertTrue(hits);self.assertLess(hits[0],.21)
                for y in (1.0,2.68):self.assertFalse([t for t in h.ray((x,y,4.70),(0,0,-1),wall) if t<.55])
            lintel=h.ray((7.5,2.76,4.70),(0,0,-1),steel);self.assertTrue(lintel);self.assertAlmostEqual(lintel[0],.41,places=5)
            self.assertFalse([t for t in h.ray((7.5,2.97,4.70),(0,0,-1),steel) if t<.6])
            angle=math.radians(85);axis=(math.cos(angle),0,math.sin(angle));normal=(-math.sin(angle),0,math.cos(angle));hinge=6.87
            for y in (.80,1.60,2.66):
                center=(hinge+axis[0]*.655,y,4.22+axis[2]*.655);org=tuple(center[i]+normal[i]*.2 for i in range(3));hits=h.ray(org,tuple(-v for v in normal),leaf);self.assertTrue(hits);self.assertAlmostEqual(hits[0],.175,places=5)
            center=(hinge+axis[0]*.655,2.85,4.22+axis[2]*.655);org=tuple(center[i]+normal[i]*.2 for i in range(3));self.assertFalse(h.ray(org,tuple(-v for v in normal),leaf))
    def test_geometry_difference_bounded_and_old_corner_attributes_elsewhere_exact(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    role=obj.doc['materials'][p['material']]['name'];attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(role,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            old=records(b);new=records(a);removed=old-new;added=new-old;self.assertTrue(removed);self.assertEqual(sum(removed.values()),sum(added.values()))
            roles={'exposed_aggregate_facade','recess_shadow','galvanized_steel','blue_green_entrance_metal','primary_entrance_brown_leaf'}
            for rec in list(removed)+list(added):
                self.assertIn(rec[0],roles)
                for corner in rec[1]:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(6.60999<=x<=8.39001 and .58399<=y<=3.25101 and 3.78699<=z<=5.52801,(condition,x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles']);self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed']);print('TRIANGLE_DELTA60',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_all_materials_and33_images_exact58(self):
        for condition,a,b in self.items:
            for key in ('materials','textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as im:im.load()
class Scope60(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING60_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate-refined');env['HOUSING60_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review60 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),421)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts60(prior.CandidateChecks):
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
    if BASELINE:return unittest.TestSuite([Finish60('test_primary_head_and_component_coherence')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish60));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope60));prior.MODELS=MODELS
    tests.addTests((Contacts60 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
