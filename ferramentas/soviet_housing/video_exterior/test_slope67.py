"""Independent slope67 geometry, resource, preservation checks."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'slope-correction67'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='slope67_helpers')
h=prior['h'];records=prior['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Slope67(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for condition in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+condition+'.glb'
            a=h.Audit((BASE/'candidate' if RED else OUT/'candidate')/name)
            b=h.Audit(BASE/'candidate'/name)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((condition,a,b))

    def test_crossfall_on_both_wings(self):
        for condition,a,b in self.items:
            roof=h.geometry(a,{'exposed_concrete'})
            # Two distinct offsets independently pin the new crossfall;
            # points lie inside the triangle at z4.7, not on edge trim.
            for side,seam in ((-1,5.89),(1,9.11)):
                for dx in (.12,.40):
                    x=seam+side*dx;z=4.70
                    expected=3.13+.25*(z-4.05)/2.01-.12*dx/.69
                    hit=h.ray((x,3.9,z),(0,-1,0),roof)
                    self.assertTrue(hit,(condition,x,z))
                    self.assertAlmostEqual(3.9-hit[0],expected,places=5)
                    underside=h.ray((x,2.7,z),(0,1,0),roof)
                    self.assertTrue(underside)
                    self.assertAlmostEqual(2.7+underside[0],3.02+.27*(z-4.05)/2.01-.12*dx/.69,places=5)

    def test_centre_and_all_outside_corner_records_preserved(self):
        for condition,a,b in self.items:
            old,new=records(b),records(a);removed,added=old-new,new-old
            self.assertTrue(removed);self.assertEqual(sum(removed.values()),sum(added.values()))
            for role,corners in list(removed)+list(added):
                self.assertIn(role,{'exposed_concrete','weathered_roof_metal'})
                positions=[dict(c)['POSITION'] for c in corners]
                self.assertTrue(all(x<=5.91 for x,y,z in positions) or all(x>=9.09 for x,y,z in positions))
                for x,y,z in positions:self.assertTrue(5.16<=x<=9.84 and 2.80<=y<=3.44 and 4.48<=z<=5.74,(x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            print('SLOPE_DELTA67',condition,sum(removed.values()),sum(added.values()),flush=True)

    def test_materials_images_and_tangents(self):
        for condition,a,b in self.items:
            for key in ('materials','textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                p=bytes(a.view(a.doc['images'][i]['bufferView'])[0])
                self.assertEqual(p,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(p)) as im:im.load()
            self.assertTrue(h.audit_tangent_basis(a)['passed'])
            self.assertEqual(a.stats['degenerate_triangles'],0)

    def test_before_models_and_canonical_and_stop_preserved(self):
        claim=json.loads((OUT/'claim.json').read_text())
        for row in claim['before_models']:self.assertEqual(sha(row['candidate']),row['sha256'])
        old=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in old['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in old['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Slope67('test_crossfall_on_both_wings')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Slope67)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
