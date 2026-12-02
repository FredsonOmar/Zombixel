"""Existing primary seams: wider irregular silhouette; exact out-of-region geometry/materials31images."""
import copy,hashlib,importlib.util,io,json,os,runpy,sys,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-32';BASE=OUT/'baseline-review30';BASELINE='--baseline' in sys.argv;MODELS=BASE/'assets/environment_3d/soviet_housing' if BASELINE else OUT/'candidate'
saved=sys.argv[:]
try:
    sys.argv=[sys.argv[0]];spec=importlib.util.spec_from_file_location('review32_prior10',Path(__file__).with_name('test_independent10.py'));prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
finally:sys.argv=saved
h=prior.h;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();NAME='primary_front_faded_rose_plinth'
class Finish32(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb';a=h.Audit(MODELS/name);b=h.Audit(BASE/'assets/environment_3d/soviet_housing'/name)
            for item in (a,b):
                report=item.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b));print('INPUT32',condition,str(a.path),sha(a.path),flush=True)
    def test_irregular_bands_geometry_width_and_center_continuity(self):
        names={'primary_horizontal_panel_sealant','primary_vertical_panel_sealant'}
        for condition,a,b in self.items:
            self.assertEqual(a.doc['nodes'][0]['extras']['components'],b.doc['nodes'][0]['extras']['components'])
            cs=[c for c in a.doc['nodes'][0]['extras']['components'] if c['name'] in ('front_floor_joint','front_vertical_joint') and c['material'] in names]
            self.assertEqual(len(cs),32)
            for c in cs:
                horizontal=c['name']=='front_floor_joint';x,y,z=c['center'];span=c['size'][0 if horizontal else 1]
                geo=[tri for tri in h.geometry(a,{c['material']}) if all(abs(p[0 if horizontal else 1]-(x if horizontal else y))<=span/2+1e-4 and abs(p[1 if horizontal else 0]-(y if horizontal else x))<.125 for p in tri)]
                old=[tri for tri in h.geometry(b,{c['material']}) if all(abs(p[0 if horizontal else 1]-(x if horizontal else y))<=span/2+1e-4 and abs(p[1 if horizontal else 0]-(y if horizontal else x))<.125 for p in tri)]
                axis=1 if horizontal else 0
                width=max(p[axis] for tri in geo for p in tri)-min(p[axis] for tri in geo for p in tri)
                previous=max(p[axis] for tri in old for p in tri)-min(p[axis] for tri in old for p in tri)
                self.assertGreater(width,previous*1.18);self.assertLess(width,.165)
                # Center continuity from modest drift and strictly positive half-width.
                for f in (-.4,-.1,.2,.4):
                    xx=x+f*span if horizontal else x;yy=y if horizontal else y+f*span
                    self.assertTrue(h.ray((xx,yy,4.65),(0,0,-1),geo))
    def test_band_width_variation_independent_and_bounded(self):
        from joint_finish32 import band_faces
        faces=band_faces('front_floor_joint',(4.5,4.5,4.506),(2.99,.03,.012),True)
        front=[face for face in faces if all(abs(p[2]-4.512)<1e-8 for p in face)]
        widths=[abs(f[3][1]-f[0][1]) for f in front]
        self.assertGreater(max(widths)-min(widths),.03)
        self.assertTrue(all(0.02<w<.20 for w in widths))
        self.assertEqual(faces,band_faces('front_floor_joint',(4.5,4.5,4.506),(2.99,.03,.012),True))
    def test_exact_preservation_outside_changed_envelopes(self):
        from collections import Counter
        def records(obj):
            rows=Counter()
            for mesh in obj.doc['meshes']:
                for p in mesh['primitives']:
                    attrs={k:obj.accessor(v)[1] for k,v in p['attributes'].items()};ids=obj.accessor(p['indices'])[1]
                    for k in range(0,len(ids),3):
                        rows[(mesh['name'],tuple(tuple((n,tuple(attrs[n][ids[k+j][0]])) for n in sorted(attrs)) for j in range(3)))]+=1
            return rows
        def bounded(rec,components):
            name,corners=rec
            if name not in {'primary_horizontal_panel_sealant','primary_vertical_panel_sealant'}:return False
            pts=[dict(c)['POSITION'] for c in corners]
            for c in components:
                if c['material']!=name or c['name'] not in ('front_floor_joint','front_vertical_joint'):continue
                horizontal=c['name']=='front_floor_joint';along=0 if horizontal else 1;cross=1-along
                if all(abs(p[along]-c['center'][along])<=c['size'][along]/2+1e-5 and abs(p[cross]-c['center'][cross])<=.121 and abs(p[2]-c['center'][2])<=.00601 for p in pts):return True
            return False
        for condition,a,b in self.items:
            components=b.doc['nodes'][0]['extras']['components'];before=records(b);now=records(a);removed=before-now;added=now-before
            self.assertTrue(removed and added)
            self.assertTrue(all(bounded(r,components) for r in removed));self.assertTrue(all(bounded(r,components) for r in added))
            self.assertEqual(a.stats['triangles']-b.stats['triangles'],sum(added.values())-sum(removed.values()));print('TRIANGLE_DELTA32',condition,sum(removed.values()),sum(added.values()),flush=True)
    def test_materials31_images_exact30_and_decode(self):
        for condition,a,b in self.items:
            self.assertEqual(a.doc['materials'],b.doc['materials']);self.assertEqual(a.doc['textures'],b.doc['textures']);self.assertEqual(a.doc['samplers'],b.doc['samplers'])
            self.assertEqual(len(a.doc['images']),31)
            for i in range(31):
                data=bytes(a.view(a.doc['images'][i]['bufferView'])[0]);self.assertEqual(data,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(data)) as im:im.load()
            self.assertEqual(a.stats['degenerate_triangles'],0);self.assertTrue(h.audit_tangent_basis(a)['passed'])
class Scope32(unittest.TestCase):
    def test_output_owner_scope_no_generation(self):
        env={k:v for k,v in os.environ.items() if k!='HOUSING32_OUT'};env['HOUSING30_OUT']='obsolete-output';builder=Path(__file__).with_name('build.py')
        with patch.dict(os.environ,env,clear=True):module=runpy.run_path(str(builder),run_name='scope28')
        self.assertEqual(module['OUT'],OUT/'candidate');env['HOUSING32_OUT']=str(OUT/'scope-probe-no-write')
        with patch.dict(os.environ,env,clear=True):over=runpy.run_path(str(builder),run_name='scope28_override')
        self.assertEqual(over['OUT'],OUT/'scope-probe-no-write');self.assertFalse(over['OUT'].exists())
        original=Path.read_text
        def read(p,*args,**kwargs):
            if p==OUT/'production-claim.json':return json.dumps({'owner':'synthetic-foreign'})
            return original(p,*args,**kwargs)
        with patch.object(Path,'read_text',read):
            with self.assertRaisesRegex(RuntimeError,'Review32 owner changed'):module['assert_owned']()
    def test_preserved_snapshot_and_other_models(self):
        snapshot=json.loads((BASE/'snapshot.json').read_text());self.assertEqual(len(snapshot),239)
        for row in snapshot.values():self.assertEqual(sha(row['snapshot']),row['sha256'])
        protected=json.loads((OUT.parent/'protected-before.json').read_text());self.assertEqual(len(protected),14)
        for p,value in protected.items():self.assertEqual(sha(p),value)
        self.assertTrue(Path('C:/Projects/regression-automation/state/STOP').exists())
def suite():
    if BASELINE:return unittest.TestSuite([Finish32('test_irregular_bands_geometry_width_and_center_continuity')])
    tests=unittest.TestSuite();tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Finish32));tests.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope32));prior.MODELS=MODELS
    tests.addTests(prior.CandidateChecks(n) for n in ('test_added_wall_apertures_and_f4_baseline',)+prior.INHERITED)
    return tests
if __name__=='__main__':sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite()).wasSuccessful())
