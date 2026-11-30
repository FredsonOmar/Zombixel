"""Independent exported checks for user-marked raised rear edges68."""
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
OUT=BASE/'raised-back68'
RED='--baseline' in sys.argv
prior=runpy.run_path(str(Path(__file__).with_name('test_fidelity65.py')),run_name='back68_helpers')
h=prior['h'];records=prior['records']
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Back68(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[]
        for c in ('conservado','envelhecido'):
            name='bloco_baixo_video_'+c+'.glb'
            before=BASE/'slope-correction67/candidate'/name
            a=h.Audit(before if RED else OUT/'candidate'/name);b=h.Audit(before)
            for obj in (a,b):
                report=obj.run()
                if report['errors']:raise AssertionError(report['errors'])
            cls.items.append((c,a,b))

    def test_rear_upstands_on_wings_and_centre(self):
        for c,a,b in self.items:
            metal=h.geometry(a,{'weathered_roof_metal'})
            for x in (5.4,5.7,7.5,9.3,9.6):
                z=4.515
                sidefall=.12*max(0,5.89-x,x-9.11)/.69
                top=3.13+.25*(z-4.05)/2.01+.15-sidefall
                bottom=3.13+.25*(z-4.05)/2.01-.01-sidefall
                high=h.ray((x,3.8,z),(0,-1,0),metal)
                low=h.ray((x,2.7,z),(0,1,0),metal)
                self.assertTrue(high);self.assertTrue(low)
                self.assertAlmostEqual(3.8-high[0],top,places=5)
                self.assertAlmostEqual(2.7+low[0],bottom,places=5)

    def test_only_rear_metal_corner_records_change(self):
        for c,a,b in self.items:
            old,new=records(b),records(a);removed,added=old-new,new-old
            self.assertTrue(removed);self.assertEqual(sum(removed.values()),sum(added.values()))
            for role,corners in list(removed)+list(added):
                self.assertEqual(role,'weathered_roof_metal')
                for corner in corners:
                    x,y,z=dict(corner)['POSITION']
                    self.assertTrue(5.19<=x<=9.81 and 2.80<=y<=3.36 and 4.49<=z<=4.54,(x,y,z))
            self.assertEqual(a.stats['triangles'],b.stats['triangles'])
            self.assertEqual(a.stats['degenerate_triangles'],0)
            self.assertTrue(h.audit_tangent_basis(a)['passed'])
            print('DELTA_BACK68',c,sum(removed.values()),sum(added.values()),flush=True)

    def test_materials_and33images_unchanged(self):
        for c,a,b in self.items:
            for key in ('materials','textures','samplers'):self.assertEqual(a.doc[key],b.doc[key])
            self.assertEqual(len(a.doc['images']),33)
            for i in range(33):
                payload=bytes(a.view(a.doc['images'][i]['bufferView'])[0])
                self.assertEqual(payload,bytes(b.view(b.doc['images'][i]['bufferView'])[0]))
                with Image.open(io.BytesIO(payload)) as im:im.load()

    def test_before_models_sources_reference_and_stop_preserved(self):
        claim=json.loads((OUT/'claim.json').read_text())
        for row in claim['before67_models']:self.assertEqual(sha(row['path']),row['sha256'])
        for row in claim['references']:self.assertEqual(sha(row['path']),row['sha256'])
        for name in ('canopy65.py','canopy_slope67.py','canopy_back68.py','build_review65.py','build_back68.py','render_back68.py'):
            self.assertEqual(sha(Path(__file__).with_name(name)),sha(OUT/'source-before'/name))
        canonical=json.loads((BASE.parent/'review-64/final-review-64.json').read_text())
        for row in canonical['records']:self.assertEqual(sha(row['model']),row['model_sha256'])
        for path,digest in canonical['protected_models'].items():self.assertEqual(sha(path),digest)
        self.assertEqual(sha('C:/Projects/regression-automation/state/STOP'),claim['STOP_sha256'])


if __name__=='__main__':
    suite=unittest.TestSuite([Back68('test_rear_upstands_on_wings_and_centre')]) if RED else unittest.defaultTestLoader.loadTestsFromTestCase(Back68)
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
