"""Independent geometry checks for separate wing/central rear profiles69."""
from pathlib import Path
import hashlib
import io
import json
import runpy
import sys
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'separate-profiles69'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='step69_helpers')
h=prior['h'];records=prior['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Step69(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+c+'.glb'
            before=BASE/'raised-back68/candidate'/name
            a=h.Audit(before if RED else OUT/'candidate'/name);b=h.Audit(before)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((c,a,b))

    def test_two_distinct_profile_heights_and_exposed_centre_end_faces(self):
        for c,a,b in self.items:
            metal=h.geometry(a,{'weathered_roof_metal'})
            z=4.515
            roof_top=3.13+.25*(z-4.05)/2.01
            for x in (5.4,5.7,5.86,5.93,7.5,9.07,9.14,9.3,9.6):
                centre=5.89<x<9.11
                top=roof_top+(.25 if centre else .15-.12*max(0,5.89-x,x-9.11)/.69)
                hit=h.ray((x,3.8,z),(0,-1,0),metal)
                self.assertTrue(hit);self.assertAlmostEqual(3.8-hit[0],top,places=5)
            # Above the lower wing terminal, rays must hit the centre's own
            # exposed end faces, not pass through a continuous level strip.
            y=roof_top+.20
            for x,direction in ((5.75,1),(9.25,-1)):
                hit=h.ray((x,y,z),(direction,0,0),metal)
                self.assertTrue(hit,(c,x,'raised end face absent'))
                self.assertAlmostEqual(hit[0],.14,places=5)

    def test_only_centre_rear_corner_records_change(self):
        for c,a,b in self.items:
            old,new=records(b),records(a);removed,added=old-new,new-old
            self.assertTrue(removed);self.assertEqual(sum(removed.values()),sum(added.values()))
            for role,corners in list(removed)+list(added):
                self.assertEqual(role,'weathered_roof_metal')
                for corner in corners:
                    x,y,z=dict(corner)['POSITION']
                    self.assertTrue(5.889<=x<=9.111 and 3.17<=y<=3.45 and 4.502<=z<=4.528,(x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])
            print('DELTA_STEP69',c,sum(removed.values()),sum(added.values()),flush=True)

    def test_materials_and33images_unchanged(self):
        for c,a,b in self.items:
            for key in ('materials','textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0])
                self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as im:im.load()

    def test_preservation(self):
        claim=json.loads((OUT/'claim.json').read_text())
        for row in claim['before68_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in claim['references']:self.assertEqual(sha(row['path']),row['sha256'])
        for path,digest in json.loads((OUT/'source-before/hashes.json').read_text()).items():self.assertEqual(sha(ROOT/path),digest)
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Step69('test_two_distinct_profile_heights_and_exposed_centre_end_faces')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Step69)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
