"""Primary fixture mounting51 and muted unlit finish; other geometry/materials exact50."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-51';BASE=OUT/'baseline-review50';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate-final'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review51_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_low_balcony_brown_pale_paint'
class Finish51(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT51',condition,str(a.path),sha(a.path),flush=True)
    def test_primary_lamp_mount_follows_roof_underside(self):
        import numpy as np
        for condition,a,b in self.items:
            comp=a.doc['nodes'][0]['extras']['components'];old=b.doc['nodes'][0]['extras']['components'];self.assertEqual(len(comp),len(old));count=0
            for c,d in zip(comp,old):
                if d['name'] in ('entrance_light_base','entrance_light_diffuser') and abs(d['center'][0]-7.5)<1e-8:
                    count+=1;nominal=d['center'][:]
                    if d['name']=='entrance_light_diffuser':nominal[1]=2.975
                    self.assertEqual(c['nominal_center'],nominal);self.assertEqual(c['nominal_size'],d['size']);self.assertEqual(c['name'],d['name']);self.assertEqual(c['material'],'primary_fixture_muted_unlit51' if d['name']=='entrance_light_diffuser' else d['material']);self.assertNotIn('center',c);self.assertTrue(c['vertices'])
                    p=np.array(c['vertices']);prior_y=p[:,1]-.27*(p[:,2]-4.05)/2.01
                    self.assertAlmostEqual(float(prior_y.min()),nominal[1]-d['size'][1]/2,places=7);self.assertAlmostEqual(float(prior_y.max()),nominal[1]+d['size'][1]/2,places=7)
                else:self.assertEqual(c,d)
            self.assertEqual(count,2)
            roof=h.geometry(a,{'exposed_concrete'});steel=h.geometry(a,{'galvanized_steel'});diff=h.geometry(a,{'primary_fixture_muted_unlit51'})
            self.assertEqual(len(diff),28)
            for x in (7.25,7.5,7.75):
                for z in (4.78,4.84,4.90):
                    lift=.27*(z-4.05)/2.01
                    hit=h.ray((x,2.8,z),(0,1,0),roof);mount=h.ray((x,3.4,z),(0,-1,0),steel);bottom=h.ray((x,2.8,z),(0,1,0),steel);topdiff=h.ray((x,3.4,z),(0,-1,0),diff)
                    self.assertTrue(hit and mount and bottom and topdiff)
                    self.assertAlmostEqual(2.8+hit[0],3.02+lift,places=5);self.assertAlmostEqual(3.4-mount[0],3.0225+lift,places=5)
                    self.assertAlmostEqual(2.8+bottom[0],2.9875+lift,places=5);self.assertAlmostEqual(3.4-topdiff[0],2.9875+lift,places=5)
    def test_only_two_lamp_solids_change(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    role=obj.doc['materials'][p['material']]['name'];role='entrance_lamp_warm_diffuser' if role=='primary_fixture_muted_unlit51' else role;attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):rows[(role,tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        for condition,a,b in self.items:
            before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertEqual(sum(removed.values()),56);self.assertEqual(sum(added.values()),56)
            for rec in list(removed)+list(added):
                self.assertIn(rec[0],{'galvanized_steel','entrance_lamp_warm_diffuser'})
                for corner in rec[1]:
                    x,y,z=dict(corner)['POSITION'];self.assertTrue(7.13999<=x<=7.86001 and 2.96149<=y<=3.1401 and 4.75499<=z<=4.92501,(condition,x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles']);print('TRIANGLE_DELTA51',condition,56,56,flush=True)
    def test_left_teal_uv1_remains_in_old_entry_region(self):
        selected=0
        for condition,a,b in self.items:
            count=0
            for mesh in a.doc['meshes']:
                if mesh['name']!='blue_green_entrance_metal':continue
                for prim in mesh['primitives']:
                    ids=[i[0] for i in a.accessor(prim['indices'])[1]];att=prim['attributes'];ps=a.accessor(att['POSITION'])[1];uvs=a.accessor(att['TEXCOORD_1'])[1]
                    for j in range(0,len(ids),3):
                        indices=ids[j:j+3];pts=[ps[i] for i in indices]
                        if not all(5.91999<=p[0]<=6.54001 and -.00001<=p[1]<=3.02001 and 4.49999<=p[2]<=5.40001 for p in pts):continue
                        front=all(p[2]>=5.33999 for p in pts)
                        backcap=all(abs(p[2]-5.34)<1e-5 for p in pts) and max(p[0] for p in pts)-min(p[0] for p in pts)<.06001
                        for i in indices:
                            x,y,z=ps[i];oldx=6.42+(x-6.23)*.48/.62 if front and not backcap else x+.26
                            self.assertAlmostEqual(uvs[i][0],(1+(oldx-7.5+1.5)/3)/3,places=5);self.assertAlmostEqual(uvs[i][1],(3.3-y)/3.3,places=5)
                        count+=1
            self.assertEqual(count,56)
    def test_old_materials32_images_exact50_and_new_unlit_only(self):
        for condition,a,b in self.items:
            self.assertEqual(len(a.doc['materials']),len(b.doc['materials'])+1)
            new=a.doc['materials'][-1];self.assertEqual(new['name'],'primary_fixture_muted_unlit51');self.assertNotIn('emissiveFactor',new);self.assertNotIn('normalTexture',new)
            pbr=new['pbrMetallicRoughness'];self.assertEqual(pbr['metallicFactor'],0);self.assertEqual(pbr['roughnessFactor'],.85)
            tone=(113,110,98);expected=[v/255/12.92 if v/255<=.04045 else ((v/255+.055)/1.055)**2.4 for v in tone]
            for v,w in zip(pbr['baseColorFactor'][:3],expected):self.assertAlmostEqual(v,w,places=9)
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
class Scope51(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING51_OUT'};env['HOUSING45_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate-final');env['HOUSING51_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review51 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),372)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
class Contacts51(prior.CandidateChecks):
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
    if BASELINE:return unittest.TestSuite([Finish51('test_primary_lamp_mount_follows_roof_underside')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish51));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope51));prior.MODELS=MODELS
    tests.addTests((Contacts51 if n=='test_sheet_panels_and_canopy_contact' else prior.CandidateChecks)(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
