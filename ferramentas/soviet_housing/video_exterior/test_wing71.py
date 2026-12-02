"""Exported checks of bounded lateral span trial71; not visual approval."""
from pathlib import Path
import hashlib,io,json,runpy,sys,unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'narrow-wings71'
RED='--baseline' in sys.argv
p=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='wing71_helpers')
h=p['h'];records=p['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Wing71(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+c+'.glb'
            before=BASE/'separate-profiles69/candidate'/name
            a=h.Audit(before if RED else OUT/'candidate'/name);b=h.Audit(before)
            for obj in (a,b):
                result=obj.run()
                if result['errors']:raise AssertionError(result['errors'])
            cls.items.append((c,a,b))

    def test_wing_span_and_unchanged_crossfall(self):
        for c,a,b in self.items:
            roof=h.geometry(a,{'exposed_concrete'})
            for side,seam in ((-1,5.89),(1,9.11)):
                for dx in (.12,.38):
                    z=4.65;x=seam+side*dx
                    hit=h.ray((x,3.9,z),(0,-1,0),roof)
                    self.assertTrue(hit)
                    expected=3.13+.25*(z-4.05)/2.01-.12*dx/.69
                    self.assertAlmostEqual(3.9-hit[0],expected,places=5)
                x=seam+side*.60;z=4.55
                hit=[d for d in h.ray((x,3.9,z),(0,-1,0),roof) if d<1]
                self.assertFalse(hit,(c,'old outer strip must be absent',x))
            wing=[v for tri in roof for v in tri if (v[0]<5.889 or v[0]>9.111) and 4.499<=v[2]<=5.701 and 2.9<v[1]<3.4]
            self.assertTrue(wing)
            self.assertAlmostEqual(min(v[0] for v in wing),5.34,places=5)
            self.assertAlmostEqual(max(v[0] for v in wing),9.66,places=5)

    def test_preserved_centre_and_bounded_all_corner_delta(self):
        for c,a,b in self.items:
            old,new=records(b),records(a);removed,added=old-new,new-old
            self.assertTrue(removed);self.assertEqual(sum(removed.values()),sum(added.values()))
            for role,corners in list(removed)+list(added):
                self.assertIn(role,{'exposed_concrete','weathered_roof_metal'})
                points=[dict(v)['POSITION'] for v in corners]
                self.assertTrue(all(x<=5.91 for x,y,z in points) or all(x>=9.09 for x,y,z in points))
                for x,y,z in points:self.assertTrue(5.16<=x<=9.84 and 2.9<=y<=3.44 and 4.48<=z<=5.74,(x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])
            print('DELTA_WING71',c,sum(removed.values()),sum(added.values()),flush=True)

    def test_resources_exact69(self):
        for c,a,b in self.items:
            for key in ('materials','textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0])
                self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as im:im.load()

    def test_baselines_and_stop_preserved(self):
        c=json.loads((OUT/'claim.json').read_text())
        for row in c['before69_models']:self.assertEqual(sha(row['path']),row['sha256'])
        prev=json.loads((BASE/'separate-profiles69/delivery69.json').read_text())
        for path,digest in prev['source_hashes'].items():self.assertEqual(sha(ROOT/path),digest)
        prev=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in prev['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in prev['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),c['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Wing71('test_wing_span_and_unchanged_crossfall')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Wing71)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
